"""Read-only, bounded M01 evidence journal; never an execution or gate authority."""

import json
import signal
import time
import uuid
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from types import FrameType
from typing import Any, Literal

from botocore.exceptions import ClientError

from workers.contracts import configuration_digest

from .common import PROFILES, TERMINAL, WAIT_SECONDS, checksum, client, read_json, save_json
from .inventory import active_jobs, network_inventory
from .run import verify_submission

POLL_SECONDS = 1
NETWORK_SECONDS = 10
MAX_API_CALLS = 20_000
MAX_ERRORS = 20
INVENTORY_CALLS = 22  # Seven network describes and five statuses on each of three queues.
READ_APIS = {
    "batch": {"describe_jobs", "describe_job_queues", "describe_compute_environments"},
    "ecs": {"describe_tasks", "describe_container_instances"},
    "ec2": {"describe_network_interfaces", "describe_instances", "describe_subnets"},
    "dynamodb": {"get_item"},
}
ReadService = Literal["batch", "ecs", "ec2", "dynamodb"]


class EvidenceMismatchError(ValueError):
    """Identity or immutable evidence changed; do not continue on another execution."""


class ObservationStop(BaseException):
    """A hard bound must escape API error recording, including SDK retry handling."""


def timestamp() -> str:
    return datetime.now(UTC).isoformat()


def select(value: dict[str, Any], fields: str) -> dict[str, Any]:
    return {key: value[key] for key in fields.split() if key in value}


def alarm_handler(_signum: int, _frame: FrameType | None) -> None:
    raise ObservationStop("deadline")


@contextmanager
def observation_deadline(seconds: int) -> Iterator[None]:
    """POSIX wall deadline also interrupts the existing inventory's longer SDK timeouts."""
    previous = signal.getsignal(signal.SIGALRM)
    if signal.getitimer(signal.ITIMER_REAL)[0]:
        raise RuntimeError("Observer requires its own process without an existing alarm")
    signal.signal(signal.SIGALRM, alarm_handler)
    signal.setitimer(signal.ITIMER_REAL, seconds)
    try:
        yield
    finally:
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)


def validate_prepared(state: dict[str, Any], request: dict[str, Any]) -> None:
    stack = state["stack"]
    queue, definition, image, device = PROFILES[state["profile"]]
    submission = state["submission"]
    digest = checksum(json.dumps(request, separators=(",", ":")).encode())
    expected = {
        "jobName": request["runId"],
        "jobQueue": stack[queue],
        "jobDefinition": stack[definition],
        "parameters": {
            "manifestBucket": state["manifest"]["bucket"],
            "manifestKey": state["manifest"]["key"],
            "manifestVersion": state["manifest"]["versionId"],
            "manifestSha256": state["manifest"]["sha256"],
        },
    }
    configuration = {
        key: request[key]
        for key in (
            "schemaVersion",
            "source",
            "sceneEntry",
            "frames",
            "blenderVersion",
            "devicePolicy",
            "render",
        )
    }
    configuration.update({"imageDigest": stack[image].split("@", 1)[1], "architecture": "X86_64"})
    identities_match = (
        request["installationId"] == stack["InstallationId"]
        and request["devicePolicy"] == device
        and request["configDigest"] == configuration_digest(configuration)
        and digest == state["manifest"]["sha256"]
        and digest == submission["parameters"]["manifestSha256"]
        and submission["tags"]["blendfarm:request-sha256"] == digest
        and submission["tags"]["blendfarm:installation-id"] == stack["InstallationId"]
    )
    if not identities_match or any(submission.get(key) != value for key, value in expected.items()):
        raise EvidenceMismatchError("Prepared request, manifest, submission, and stack differ")


def task_evidence(task: dict[str, Any]) -> dict[str, Any]:
    result = select(
        task,
        "taskArn clusterArn containerInstanceArn taskDefinitionArn launchType platformVersion "
        "availabilityZone lastStatus desiredStatus createdAt connectivityAt pullStartedAt "
        "pullStoppedAt startedAt stoppingAt executionStoppedAt stoppedAt stopCode cpu memory",
    )
    result["containers"] = [
        select(
            container, "containerArn name image imageDigest lastStatus exitCode networkInterfaces"
        )
        for container in task.get("containers", [])
    ]
    result["attachments"] = [
        {
            "id": item.get("id"),
            "type": item.get("type"),
            "status": item.get("status"),
            "details": [select(detail, "name value") for detail in item.get("details", [])],
        }
        for item in task.get("attachments", [])
        if item.get("type") == "ElasticNetworkInterface"
    ]
    return result


def task_interfaces(task: dict[str, Any]) -> list[str]:
    return sorted(
        {
            detail["value"]
            for attachment in task.get("attachments", [])
            if attachment.get("type") == "ElasticNetworkInterface"
            for detail in attachment.get("details", [])
            if detail.get("name") == "networkInterfaceId"
        }
    )


def zero_capacity(resources: dict[str, Any]) -> bool:
    if resources["type"] in {"FARGATE", "FARGATE_SPOT"}:
        return True
    return bool(resources["minvCpus"] == 0 and resources["desiredvCpus"] == 0)


def drained(network: dict[str, Any], environments: list[dict[str, Any]]) -> bool:
    instances = [
        instance
        for reservation in network["instances"]["Reservations"]
        for instance in reservation["Instances"]
        if instance["State"]["Name"] != "terminated"
    ]
    return (
        bool(environments)
        and not network["activeJobs"]
        and not network["interfaces"]["NetworkInterfaces"]
        and not instances
        and all(zero_capacity(environment["computeResources"]) for environment in environments)
    )


class Observer:
    def __init__(self, work_dir: Path, seconds: int) -> None:
        if not 1 <= seconds <= WAIT_SECONDS:
            raise ValueError(f"max-seconds must be between 1 and {WAIT_SECONDS}")
        self.work_dir = work_dir
        self.seconds = seconds
        session = datetime.now(UTC).strftime("%Y%m%dT%H%M%S") + "-" + uuid.uuid4().hex[:8]
        self.directory = work_dir / "observations" / session
        self.directory.mkdir(parents=True, exist_ok=False)
        self.clients: dict[str, Any] = {}
        self.state: dict[str, Any] = {}
        self.request: dict[str, Any] = {}
        self.relations: dict[str, Any] = {}
        self.job_id: str | None = None
        self.task_arn: str | None = None
        self.terminal: str | None = None
        self.calls = 0
        self.errors = 0
        self.sequence = 0
        self.next_network = 0.0
        self.coverage: set[str] = set()
        self.latest_task_snapshot: str | None = None
        self.snapshot: dict[str, Any] = {}

    def reserve(self, count: int = 1) -> None:
        if self.calls + count > MAX_API_CALLS:
            raise ObservationStop("api-call-bound")
        self.calls += count

    def api(self, service: ReadService, operation: str, **kwargs: Any) -> dict[str, Any]:
        if operation not in READ_APIS.get(service, set()):
            raise EvidenceMismatchError("Observer refuses an API outside its read-only allowlist")
        self.reserve()
        if service not in self.clients:
            self.clients[service] = client(service, self.state["region"])
        result: dict[str, Any] = getattr(self.clients[service], operation)(**kwargs)
        if result.get("nextToken") or result.get("NextToken"):
            raise RuntimeError("One-page observation bound exceeded")
        return result

    def section(self, name: str, action: Callable[[], Any]) -> Any:
        started = timestamp()
        self.snapshot[name] = {"startedAt": started, "status": "incomplete"}
        try:
            value = action()
        except EvidenceMismatchError as error:
            self.snapshot[name]["error"] = {"type": type(error).__name__}
            raise
        except Exception as error:
            self.errors += 1
            # Never serialize exception messages: provider errors may contain signed URLs.
            record = {"type": type(error).__name__}
            if isinstance(error, ClientError):
                record["code"] = str(error.response["Error"]["Code"])
            self.snapshot[name].update({"status": "error", "error": record})
            if self.errors >= MAX_ERRORS:
                raise ObservationStop("error-bound") from error
            return None
        status = (
            "incomplete"
            if isinstance(value, dict) and value.get("status") == "missing"
            else "captured"
        )
        self.snapshot[name] = {
            "startedAt": started,
            "capturedAt": timestamp(),
            "status": status,
            "value": value,
        }
        return value

    def read_state(self) -> dict[str, Any]:
        state = read_json(self.work_dir / "state.json")
        request = read_json(self.work_dir / "request.json")
        validate_prepared(state, request)
        immutable = {key: value for key, value in state.items() if key not in {"jobId", "status"}}
        if self.state and immutable != self.state:
            raise EvidenceMismatchError("Prepared evidence changed while observing")
        job_id = state.get("jobId")
        if self.job_id and job_id != self.job_id:
            raise EvidenceMismatchError("Recorded provider execution changed or disappeared")
        self.state, self.request, self.job_id = immutable, request, job_id
        return {"status": state["status"], "jobId": job_id, "awaitingJobId": not job_id}

    def relationships(self) -> dict[str, Any]:
        stack = self.state["stack"]
        queues = [
            stack[key] for key in ("FargateQueueArn", "GpuSpotQueueArn", "GpuOnDemandQueueArn")
        ]
        found = self.api("batch", "describe_job_queues", jobQueues=queues)["jobQueues"]
        if {item["jobQueueArn"] for item in found} != set(queues):
            raise EvidenceMismatchError("Exact stack queues were not returned")
        if any(len(item["computeEnvironmentOrder"]) != 1 for item in found):
            raise EvidenceMismatchError(
                "Smoke queue must resolve to exactly one compute environment"
            )
        links = {
            item["jobQueueArn"]: item["computeEnvironmentOrder"][0]["computeEnvironment"]
            for item in found
        }
        environments = self.api(
            "batch",
            "describe_compute_environments",
            computeEnvironments=sorted(set(links.values())),
        )["computeEnvironments"]
        if {item["computeEnvironmentArn"] for item in environments} != set(links.values()):
            raise EvidenceMismatchError("Exact queue compute environments were not returned")
        self.verify_network(environments)
        result = {
            "queueEnvironments": links,
            "environments": [
                select(item, "computeEnvironmentArn ecsClusterArn state status computeResources")
                for item in environments
            ],
        }
        if self.relations:
            old = {
                item["computeEnvironmentArn"]: item["ecsClusterArn"]
                for item in self.relations["environments"]
            }
            new = {item["computeEnvironmentArn"]: item["ecsClusterArn"] for item in environments}
            if links != self.relations["queueEnvironments"] or new != old:
                raise EvidenceMismatchError("Queue, compute environment, or ECS cluster changed")
        self.relations = result
        return result

    def verify_network(self, environments: list[dict[str, Any]]) -> None:
        stack = self.state["stack"]
        resources = [item["computeResources"] for item in environments]
        if any(
            stack["WorkerSecurityGroupId"] not in item["securityGroupIds"] for item in resources
        ):
            raise EvidenceMismatchError("Compute environment is outside the stack security group")
        ids = sorted({subnet for item in resources for subnet in item["subnets"]})
        subnets = self.api("ec2", "describe_subnets", SubnetIds=ids)["Subnets"]
        if {item["SubnetId"] for item in subnets} != set(ids) or any(
            item["VpcId"] != stack["WorkerVpcId"] for item in subnets
        ):
            raise EvidenceMismatchError("Compute environment is outside the stack VPC")

    def batch_job(self) -> dict[str, Any]:
        jobs = self.api("batch", "describe_jobs", jobs=[self.job_id])["jobs"]
        if not jobs:
            return {"status": "missing", "jobId": self.job_id}
        if len(jobs) != 1 or jobs[0].get("jobId") != self.job_id:
            raise EvidenceMismatchError("Batch returned a different provider execution")
        job = jobs[0]
        try:
            verify_submission(job, self.state["submission"])
        except RuntimeError as error:
            raise EvidenceMismatchError("Batch submission identity differs") from error
        expected = self.state["stack"][PROFILES[self.state["profile"]][2]]
        if job.get("container", {}).get("image") != expected:
            raise EvidenceMismatchError("Batch execution image differs from the pinned candidate")
        containers = [job.get("container", {})] + [
            attempt.get("container", {}) for attempt in job.get("attempts", [])
        ]
        arns = {item["taskArn"] for item in containers if item.get("taskArn")}
        if len(arns) > 1 or (self.task_arn and arns and self.task_arn not in arns):
            raise EvidenceMismatchError("One prepared attempt resolved to different ECS tasks")
        self.task_arn = next(iter(arns), self.task_arn)
        if job["status"] in TERMINAL:
            self.terminal = job["status"]
        self.coverage.add("batchIdentity")
        result = select(
            job, "jobId jobArn jobName jobQueue jobDefinition status createdAt startedAt stoppedAt"
        )
        result["container"] = select(
            job.get("container", {}),
            "image taskArn containerInstanceArn exitCode logStreamName networkInterfaces",
        )
        return result

    def claim(self) -> dict[str, Any]:
        request = self.request
        key = {
            "PK": {"S": f"I#{request['installationId']}#RUN#{request['runId']}"},
            "SK": {"S": f"TASK#{request['taskId']}#ATTEMPT#{request['attempt']}"},
        }
        item = self.api(
            "dynamodb",
            "get_item",
            TableName=self.state["stack"]["CoordinationTable"],
            Key=key,
            ConsistentRead=True,
        ).get("Item")
        if item is None:
            return {"status": "missing", "consistentRead": True}
        expected = {
            **key,
            "configDigest": {"S": request["configDigest"]},
            "requestDigest": {"S": f"sha256:{self.state['manifest']['sha256']}"},
        }
        if any(item.get(name) != value for name, value in expected.items()):
            raise EvidenceMismatchError("Coordination record differs from the prepared request")
        winner = item.get("winnerBatchJobId", {}).get("S")
        if self.job_id and winner and winner != self.job_id:
            raise EvidenceMismatchError("Coordination winner differs from the recorded provider")
        if self.job_id and winner == self.job_id:
            self.coverage.add("claimWinner")
        if all(item.get(field, {}).get("N") for field in ("claimedAt", "heartbeatAt")) and all(
            int(item[field]["N"]) >= 0 for field in ("claimedAt", "heartbeatAt")
        ):
            self.coverage.add("claimTimes")
        return {
            "consistentRead": True,
            "item": select(
                item,
                "PK SK configDigest requestDigest eligible revoked winnerBatchJobId "
                "winnerExecutionId claimedAt heartbeatAt currentPhase currentFrame",
            ),
        }

    def task(self) -> dict[str, Any]:
        environment = self.relations["queueEnvironments"][self.state["submission"]["jobQueue"]]
        cluster = next(
            item["ecsClusterArn"]
            for item in self.relations["environments"]
            if item["computeEnvironmentArn"] == environment
        )
        response = self.api("ecs", "describe_tasks", cluster=cluster, tasks=[self.task_arn])
        tasks = response["tasks"]
        if not tasks:
            return {
                "status": "missing",
                "taskArn": self.task_arn,
                "failureReasons": [item.get("reason") for item in response.get("failures", [])],
            }
        if len(tasks) != 1 or tasks[0].get("taskArn") != self.task_arn:
            raise EvidenceMismatchError("ECS returned a different task")
        task = tasks[0]
        if task.get("clusterArn") != cluster:
            raise EvidenceMismatchError("Task is outside its queue's ECS cluster")
        expected = self.state["stack"][PROFILES[self.state["profile"]][2]].split("@", 1)[1]
        worker = [
            item
            for item in task.get("containers", [])
            if item.get("image") == self.state["stack"][PROFILES[self.state["profile"]][2]]
        ]
        if any(item.get("imageDigest") and item["imageDigest"] != expected for item in worker):
            raise EvidenceMismatchError("ECS task image digest differs from the pinned candidate")
        if any(item.get("imageDigest") == expected for item in worker):
            self.coverage.add("taskImageDigest")
        if all(
            task.get(key) for key in ("createdAt", "pullStartedAt", "pullStoppedAt", "startedAt")
        ):
            self.coverage.add("taskPullTimes")
        if task.get("lastStatus") == "STOPPED":
            self.coverage.add("taskStopped")
        evidence = task_evidence(task)
        self.snapshot["task"]["value"] = evidence
        self.latest_task_snapshot = f"{self.sequence:06d}.json"
        ids = task_interfaces(task)
        if ids:
            self.section("taskInterfaces", lambda: self.interfaces(ids))
        if task.get("containerInstanceArn"):
            self.section("containerInstance", lambda: self.container_instance(cluster, task))
        return evidence

    def interfaces(self, ids: list[str]) -> dict[str, Any]:
        try:
            result = self.api("ec2", "describe_network_interfaces", NetworkInterfaceIds=ids)
        except ClientError as error:
            if error.response["Error"]["Code"] != "InvalidNetworkInterfaceID.NotFound":
                raise
            return {"status": "missing", "requestedInterfaces": ids}
        interfaces = result["NetworkInterfaces"]
        if any(
            item["VpcId"] != self.state["stack"]["WorkerVpcId"]
            or item["NetworkInterfaceId"] not in ids
            for item in interfaces
        ):
            raise EvidenceMismatchError("Task interface differs from the requested identity or VPC")
        if any(item.get("Association", {}).get("PublicIp") for item in interfaces):
            self.coverage.add("publicAddress")
        if {item["NetworkInterfaceId"] for item in interfaces} != set(ids):
            return {"status": "missing", "requestedInterfaces": ids}
        return {
            "interfaces": [
                select(
                    item,
                    "NetworkInterfaceId VpcId SubnetId Status PrivateIpAddress "
                    "PrivateIpAddresses Association Attachment Groups",
                )
                for item in interfaces
            ]
        }

    def container_instance(self, cluster: str, task: dict[str, Any]) -> dict[str, Any]:
        arn = task["containerInstanceArn"]
        items = self.api(
            "ecs", "describe_container_instances", cluster=cluster, containerInstances=[arn]
        )["containerInstances"]
        if not items:
            return {"status": "missing", "containerInstanceArn": arn}
        if len(items) != 1 or items[0]["containerInstanceArn"] != arn:
            raise EvidenceMismatchError("ECS returned a different container instance")
        item = items[0]
        result = select(
            item,
            "containerInstanceArn ec2InstanceId status agentConnected registeredAt "
            "versionInfo registeredResources remainingResources",
        )
        result["attributes"] = [
            select(attribute, "name value")
            for attribute in item.get("attributes", [])
            if attribute["name"].startswith("ecs.")
        ]
        result["driverReports"] = [
            attribute
            for attribute in result["attributes"]
            if attribute.get("value")
            and "driver" in attribute["name"].lower()
            and ("gpu" in attribute["name"].lower() or "nvidia" in attribute["name"].lower())
        ]
        result["driverEvidenceSource"] = "ECS-reported attributes, not an nvidia-smi probe"
        self.snapshot["containerInstance"]["value"] = result
        if result["driverReports"]:
            self.coverage.add("providerDriverReport")
        response = self.api("ec2", "describe_instances", InstanceIds=[item["ec2InstanceId"]])
        instances = [
            instance
            for reservation in response["Reservations"]
            for instance in reservation["Instances"]
        ]
        for instance in instances:
            # EC2 removes network identity fields after the exact host terminates.
            retired = instance.get("State", {}).get("Name") == "terminated"
            vpc = instance.get("VpcId")
            if instance.get("InstanceId") != item["ec2InstanceId"] or (
                vpc != self.state["stack"]["WorkerVpcId"] and (vpc is not None or not retired)
            ):
                raise EvidenceMismatchError(
                    "Container host is outside the task identity or stack VPC"
                )
        result["instances"] = [
            select(
                instance,
                "InstanceId ImageId InstanceType InstanceLifecycle LaunchTime State VpcId "
                "SubnetId PrivateIpAddress PublicIpAddress NetworkInterfaces "
                "BlockDeviceMappings MetadataOptions",
            )
            for instance in instances
        ]
        if any(instance.get("PublicIpAddress") for instance in instances):
            self.coverage.add("publicAddress")
        if any(
            instance.get("VpcId") == self.state["stack"]["WorkerVpcId"] and instance.get("ImageId")
            for instance in instances
        ):
            self.coverage.add("hostAmi")
        return result

    def network(self) -> dict[str, Any]:
        self.reserve(INVENTORY_CALLS)
        result = network_inventory(self.state["region"], self.state["stack"])
        result["activeJobs"] = active_jobs(self.state["region"], self.state["stack"])
        self.coverage.add("networkInventory")
        return result

    def capture(self) -> bool:
        if self.section("state", self.read_state) is None:
            return False
        due = time.monotonic() >= self.next_network
        if due or not self.relations:
            self.section("relationships", self.relationships)
        batch = self.section("batch", self.batch_job) if self.job_id else None
        self.section("coordination", self.claim)
        if self.task_arn and self.relations:
            self.section("task", self.task)
        if not due:
            return False
        network = self.section("network", self.network)
        self.next_network = time.monotonic() + NETWORK_SECONDS
        relationships = self.snapshot.get("relationships", {}).get("value")
        settled = batch and batch.get("status") in TERMINAL
        if settled and network and relationships:
            return drained(network, relationships["environments"])
        return False

    def poll(self) -> str:
        while True:
            self.sequence += 1
            self.snapshot = {"sequence": self.sequence, "startedAt": timestamp()}
            try:
                if self.capture():
                    return "terminal-and-drained"
            finally:
                self.snapshot["capturedAt"] = timestamp()
                self.snapshot["gateStatus"] = "NOT_EVALUATED"
                save_json(self.directory / f"{self.sequence:06d}.json", self.snapshot)
            time.sleep(POLL_SECONDS)

    def run(self) -> dict[str, Any]:
        reason = "deadline"
        started = timestamp()
        try:
            with observation_deadline(self.seconds):
                reason = self.poll()
        except ObservationStop as error:
            reason = str(error)
        except EvidenceMismatchError:
            reason = "identity-mismatch"
        except KeyboardInterrupt:
            reason = "interrupted"
        except Exception as error:
            reason = "observer-error"
            self.snapshot["observerError"] = {"type": type(error).__name__}
        if reason != "terminal-and-drained":
            save_json(
                self.directory / "stop.json",
                {
                    "stopReason": reason,
                    "status": "incomplete",
                    "partialSnapshot": self.snapshot,
                },
            )
        snapshot_path = self.directory / f"{self.sequence:06d}.json"
        if self.sequence and not snapshot_path.exists():
            save_json(snapshot_path, self.snapshot)
        required = {
            "batchIdentity",
            "claimWinner",
            "claimTimes",
            "taskImageDigest",
            "taskPullTimes",
            "taskStopped",
            "publicAddress",
            "networkInventory",
        }
        if self.state.get("profile", "").startswith("gpu-"):
            required.update({"hostAmi", "providerDriverReport"})
        missing = sorted(required - self.coverage)
        summary = {
            "startedAt": started,
            "finishedAt": timestamp(),
            "stopReason": reason,
            "maxSeconds": self.seconds,
            "pollSeconds": POLL_SECONDS,
            "networkSeconds": NETWORK_SECONDS,
            "maxApiCalls": MAX_API_CALLS,
            "reservedApiCalls": self.calls,
            "maxErrors": MAX_ERRORS,
            "errors": self.errors,
            "snapshots": self.sequence,
            "jobId": self.job_id,
            "terminalStatus": self.terminal,
            "physicalDrainObserved": reason == "terminal-and-drained",
            "lastTaskSnapshot": self.latest_task_snapshot,
            "missingEvidence": missing,
            "evidenceStatus": "captured"
            if not missing and not self.errors and reason == "terminal-and-drained"
            else "incomplete",
            "gateStatus": "NOT_EVALUATED",
            "limits": (
                "Read-only observations; no submission, stop, retry, output verification, "
                "or gate certification. Driver attributes are provider reports, "
                "not runtime driver proof."
            ),
        }
        save_json(self.directory / "summary.json", summary)
        print(f"Observer {summary['evidenceStatus']}: {reason}; evidence in {self.directory}")
        return summary


def observe(args: Any) -> None:
    summary = Observer(args.work_dir, args.max_seconds).run()
    if summary["evidenceStatus"] == "incomplete":
        raise SystemExit(2)
