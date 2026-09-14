"""Evidence must survive ephemeral provider objects without adopting another execution."""

import json
import signal
import time
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError

from tools.smoke import observe as observation
from tools.smoke.common import checksum, read_json, save_json
from tools.smoke.observe import EvidenceMismatchError, ObservationStop, Observer
from tools.smoke.prepare import request_manifest

DIGEST = "sha256:" + "a" * 64
IMAGE = "registry.example/cpu@" + DIGEST


@pytest.fixture
def prepared_dir(tmp_path: Path) -> Path:
    fixture = read_json(Path("packages/contracts/fixtures/render-task-request.valid.json"))
    request = request_manifest(
        {
            "installationId": "install_smoke",
            "runId": "run_smoke",
            "device": "CPU",
            "blenderVersion": "4.5.13",
            "imageDigest": DIGEST,
        },
        fixture["source"],
    )
    digest = checksum(json.dumps(request, separators=(",", ":")).encode())
    state = {
        "status": "PREPARED",
        "region": "us-east-2",
        "profile": "utility",
        "stack": {
            "InstallationId": "install_smoke",
            "WorkerVpcId": "vpc-smoke",
            "WorkerSecurityGroupId": "sg-smoke",
            "CoordinationTable": "coordination",
            "FargateQueueArn": "queue-fargate",
            "GpuSpotQueueArn": "queue-spot",
            "GpuOnDemandQueueArn": "queue-ondemand",
            "UtilityDefinitionArn": "definition:1",
            "CpuImageUri": IMAGE,
        },
        "manifest": {
            "bucket": "bucket",
            "key": "request",
            "versionId": "version",
            "sha256": digest,
        },
        "submission": {
            "jobName": "run_smoke",
            "jobQueue": "queue-fargate",
            "jobDefinition": "definition:1",
            "parameters": {
                "manifestBucket": "bucket",
                "manifestKey": "request",
                "manifestVersion": "version",
                "manifestSha256": digest,
            },
            "tags": {
                "blendfarm:installation-id": "install_smoke",
                "blendfarm:request-sha256": digest,
            },
        },
    }
    save_json(tmp_path / "request.json", request)
    save_json(tmp_path / "state.json", state)
    return tmp_path


class Cloud:
    """Only read APIs exist; phases represent preparation, running, terminal, and drain."""

    def __init__(self, work_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
        self.work_dir = work_dir
        self.phase = 0
        self.state = read_json(work_dir / "state.json")
        self.request = read_json(work_dir / "request.json")
        self.clients = {
            name: Mock(spec_set=sorted(methods)) for name, methods in observation.READ_APIS.items()
        }
        batch = self.clients["batch"]
        batch.describe_job_queues.return_value = {
            "jobQueues": [
                {
                    "jobQueueArn": f"queue-{name}",
                    "computeEnvironmentOrder": [{"computeEnvironment": f"ce-{name}"}],
                }
                for name in ("fargate", "spot", "ondemand")
            ]
        }
        batch.describe_compute_environments.return_value = {
            "computeEnvironments": [
                {
                    "computeEnvironmentArn": f"ce-{name}",
                    "ecsClusterArn": f"cluster-{name}",
                    "computeResources": {
                        "type": "FARGATE" if name == "fargate" else "EC2",
                        "subnets": ["subnet-smoke"],
                        "securityGroupIds": ["sg-smoke"],
                        "minvCpus": 0,
                        "desiredvCpus": 0,
                    },
                }
                for name in ("fargate", "spot", "ondemand")
            ]
        }
        batch.describe_jobs.side_effect = lambda **_kwargs: {"jobs": [self.job()]}
        self.clients["ecs"].describe_tasks.side_effect = lambda **_kwargs: self.tasks()
        self.clients["ec2"].describe_subnets.return_value = {
            "Subnets": [{"SubnetId": "subnet-smoke", "VpcId": "vpc-smoke"}]
        }
        self.clients["ec2"].describe_network_interfaces.return_value = {
            "NetworkInterfaces": [
                {
                    "NetworkInterfaceId": "eni-task",
                    "VpcId": "vpc-smoke",
                    "PrivateIpAddress": "10.0.0.2",
                    "Association": {"PublicIp": "192.0.2.1"},
                }
            ]
        }
        self.clients["dynamodb"].get_item.side_effect = lambda **_kwargs: {"Item": self.claim()}
        monkeypatch.setattr(observation, "client", lambda service, _region: self.clients[service])
        monkeypatch.setattr(
            observation, "network_inventory", lambda _region, _stack: self.network()
        )
        monkeypatch.setattr(observation, "active_jobs", lambda _region, _stack: [])
        monkeypatch.setattr(time, "monotonic", lambda: self.phase * 11.0)
        monkeypatch.setattr(time, "sleep", self.advance)

    def advance(self, _seconds: float) -> None:
        self.phase += 1
        if self.phase > 3:
            raise ObservationStop("deadline")
        self.state.update({"status": "SUBMITTED", "jobId": "job-smoke"})
        save_json(self.work_dir / "state.json", self.state)

    def job(self) -> dict[str, Any]:
        return {
            **self.state["submission"],
            "jobId": "job-smoke",
            "status": "SUCCEEDED" if self.phase >= 2 else "STARTING",
            "container": {"image": IMAGE, "taskArn": "task-smoke"},
        }

    def claim(self) -> dict[str, Any]:
        item = {
            "PK": {"S": "I#install_smoke#RUN#run_smoke"},
            "SK": {"S": "TASK#000001#ATTEMPT#1"},
            "configDigest": {"S": self.request["configDigest"]},
            "requestDigest": {"S": "sha256:" + self.state["manifest"]["sha256"]},
            "eligible": {"BOOL": True},
            "revoked": {"BOOL": False},
        }
        if self.phase:
            item.update(
                {
                    "winnerBatchJobId": {"S": "job-smoke"},
                    "claimedAt": {"N": "100"},
                    "heartbeatAt": {"N": "101"},
                    "winnerExecutionId": {"S": "execution"},
                }
            )
        return item

    def tasks(self) -> dict[str, Any]:
        if self.phase >= 3:
            return {"tasks": [], "failures": [{"arn": "task-smoke", "reason": "MISSING"}]}
        return {
            "tasks": [
                {
                    "taskArn": "task-smoke",
                    "clusterArn": "cluster-fargate",
                    "lastStatus": "STOPPED" if self.phase >= 2 else "RUNNING",
                    "createdAt": 1,
                    "pullStartedAt": 2,
                    "pullStoppedAt": 3,
                    "startedAt": 4,
                    "stoppedAt": 5 if self.phase >= 2 else None,
                    "containers": [{"image": IMAGE, "imageDigest": DIGEST}],
                    "attachments": [
                        {
                            "type": "ElasticNetworkInterface",
                            "details": [{"name": "networkInterfaceId", "value": "eni-task"}],
                        }
                    ],
                    "overrides": {
                        "containerOverrides": [
                            {
                                "environment": [
                                    {
                                        "name": "AWS_CONTAINER_CREDENTIALS_RELATIVE_URI",
                                        "value": "credential-secret",
                                    }
                                ]
                            }
                        ]
                    },
                }
            ]
        }

    def network(self) -> dict[str, Any]:
        return {
            "instances": {"Reservations": []},
            "interfaces": {
                "NetworkInterfaces": [] if self.phase >= 3 else [{"NetworkInterfaceId": "eni-task"}]
            },
        }


def test_prestarted_observer_preserves_terminal_task_after_disappearance(
    prepared_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    Cloud(prepared_dir, monkeypatch)
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    first = read_json(observer.directory / "000001.json")
    stopped = read_json(observer.directory / "000003.json")
    drained = read_json(observer.directory / "000004.json")
    assert first["state"]["value"]["awaitingJobId"] is True
    assert stopped["task"]["value"]["lastStatus"] == "STOPPED"
    assert stopped["task"]["value"]["pullStartedAt"] == 2
    assert (
        stopped["taskInterfaces"]["value"]["interfaces"][0]["Association"]["PublicIp"]
        == "192.0.2.1"
    )
    assert drained["task"]["status"] == "incomplete"
    assert summary["lastTaskSnapshot"] == "000003.json"
    assert summary["stopReason"] == "terminal-and-drained"
    assert summary["gateStatus"] == "NOT_EVALUATED"
    assert summary["evidenceStatus"] == "captured"
    assert "credential-secret" not in (observer.directory / "000003.json").read_text()
    assert read_json(prepared_dir / "state.json")["status"] == "SUBMITTED"


def test_corrupted_request_stops_before_any_cloud_read(
    prepared_dir: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    request = read_json(prepared_dir / "request.json")
    request["frames"] = [2]
    save_json(prepared_dir / "request.json", request)
    factory = Mock(side_effect=AssertionError("No AWS read is safe after corruption"))
    monkeypatch.setattr(observation, "client", factory)
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    assert summary["stopReason"] == "identity-mismatch"
    assert summary["evidenceStatus"] == "incomplete"
    factory.assert_not_called()


@pytest.mark.parametrize("boundary", ["batch", "task", "coordination"])
def test_foreign_execution_evidence_is_not_adopted(
    prepared_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
    boundary: str,
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.advance(0)
    if boundary == "batch":
        cloud.clients["batch"].describe_jobs.side_effect = None
        cloud.clients["batch"].describe_jobs.return_value = {
            "jobs": [{**cloud.job(), "jobDefinition": "definition:2"}]
        }
    elif boundary == "task":
        response = cloud.tasks()
        response["tasks"][0]["containers"][0]["imageDigest"] = "sha256:" + "b" * 64
        cloud.clients["ecs"].describe_tasks.side_effect = None
        cloud.clients["ecs"].describe_tasks.return_value = response
    else:
        item = cloud.claim()
        item["winnerBatchJobId"] = {"S": "foreign-job"}
        cloud.clients["dynamodb"].get_item.side_effect = None
        cloud.clients["dynamodb"].get_item.return_value = {"Item": item}
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    assert summary["stopReason"] == "identity-mismatch"
    assert summary["evidenceStatus"] == "incomplete"


def test_failed_start_can_physically_drain_without_claim_or_task_evidence(
    prepared_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.advance(0)
    cloud.phase = 3
    cloud.clients["batch"].describe_jobs.side_effect = None
    cloud.clients["batch"].describe_jobs.return_value = {
        "jobs": [{**cloud.job(), "status": "FAILED"}]
    }
    cloud.clients["dynamodb"].get_item.side_effect = None
    cloud.clients["dynamodb"].get_item.return_value = {}
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    assert summary["stopReason"] == "terminal-and-drained"
    assert summary["physicalDrainObserved"] is True
    assert "claimWinner" in summary["missingEvidence"]
    assert "taskPullTimes" in summary["missingEvidence"]
    assert summary["evidenceStatus"] == "incomplete"
    assert read_json(observer.directory / "000001.json")["coordination"]["status"] == "incomplete"


def test_deadline_during_eni_read_retains_already_observed_task(
    prepared_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.advance(0)
    cloud.clients["ec2"].describe_network_interfaces.side_effect = ObservationStop("deadline")
    previous_handler = signal.getsignal(signal.SIGALRM)
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    partial = read_json(observer.directory / "stop.json")["partialSnapshot"]
    assert partial["task"]["value"]["pullStoppedAt"] == 3
    assert partial["taskInterfaces"]["status"] == "incomplete"
    assert summary["evidenceStatus"] == "incomplete"
    assert signal.getsignal(signal.SIGALRM) == previous_handler
    assert signal.getitimer(signal.ITIMER_REAL) == (0.0, 0.0)


@pytest.mark.parametrize("code", ["InvalidNetworkInterfaceID.NotFound", "UnauthorizedOperation"])
def test_stopped_task_outlives_eni(
    prepared_dir: Path, monkeypatch: pytest.MonkeyPatch, code: str
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.phase = 2
    stopped = cloud.tasks()
    cloud.phase = 0
    cloud.clients["ecs"].describe_tasks.side_effect = lambda **_kwargs: (
        stopped if cloud.phase >= 3 else cloud.tasks()
    )
    original_interfaces = cloud.clients["ec2"].describe_network_interfaces.return_value

    def interfaces(**_kwargs: Any) -> dict[str, Any]:
        if cloud.phase >= 3:
            raise ClientError({"Error": {"Code": code}}, "DescribeNetworkInterfaces")
        return dict(original_interfaces)

    cloud.clients["ec2"].describe_network_interfaces.side_effect = interfaces
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    retired = code == "InvalidNetworkInterfaceID.NotFound"
    assert summary["physicalDrainObserved"] is True
    assert summary["evidenceStatus"] == ("captured" if retired else "incomplete")
    assert summary["errors"] == (0 if retired else 1)
    earlier = read_json(observer.directory / "000002.json")
    assert earlier["taskInterfaces"]["value"]["interfaces"][0]["Association"]["PublicIp"]


@pytest.mark.parametrize("failure", ["deadline", "denied"])
def test_host_read_failure_retains_ecs_driver_evidence(
    prepared_dir: Path, monkeypatch: pytest.MonkeyPatch, failure: str
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.advance(0)
    task = cloud.tasks()
    task["tasks"][0]["containerInstanceArn"] = "host-smoke"
    cloud.clients["ecs"].describe_tasks.side_effect = None
    cloud.clients["ecs"].describe_tasks.return_value = task
    cloud.clients["ecs"].describe_container_instances.return_value = {
        "containerInstances": [
            {
                "containerInstanceArn": "host-smoke",
                "ec2InstanceId": "i-smoke",
                "attributes": [{"name": "ecs.gpu-driver-version", "value": "580.159.03"}],
                "registeredResources": [{"name": "GPU", "stringSetValue": ["gpu-smoke"]}],
            }
        ]
    }
    cloud.clients["ec2"].describe_instances.side_effect = (
        ObservationStop("deadline")
        if failure == "deadline"
        else ClientError({"Error": {"Code": "UnauthorizedOperation"}}, "DescribeInstances")
    )
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    snapshot = read_json(observer.directory / f"{summary['snapshots']:06d}.json")
    host = snapshot["containerInstance"]
    assert host["value"]["driverReports"][0]["value"] == "580.159.03"
    assert host["value"]["registeredResources"][0]["stringSetValue"] == ["gpu-smoke"]
    assert host["status"] == ("incomplete" if failure == "deadline" else "error")
    assert summary["evidenceStatus"] == "incomplete"


def test_corrupt_state_is_bounded_without_leaking_error_content(
    prepared_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    (prepared_dir / "state.json").write_text("not-json signed-secret")
    monkeypatch.setattr(time, "sleep", lambda _seconds: None)
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    assert summary["stopReason"] == "error-bound"
    assert summary["errors"] == observation.MAX_ERRORS
    assert summary["reservedApiCalls"] == 0
    assert "signed-secret" not in (observer.directory / "stop.json").read_text()


def test_mutation_and_api_exhaustion_fail_closed(prepared_dir: Path) -> None:
    observer = Observer(prepared_dir, 30)
    with pytest.raises(EvidenceMismatchError):
        observer.api("batch", "submit_job", jobName="never-submit")
    observer.calls = observation.MAX_API_CALLS
    with pytest.raises(ObservationStop, match="api-call-bound"):
        observer.api("batch", "describe_jobs", jobs=["job-smoke"])


@pytest.mark.parametrize(
    "retired_shape", ["missing-vpc", "live-missing-vpc", "foreign-vpc", "foreign-instance"]
)
def test_host_retirement_preserves_drain_without_weakening_identity(
    prepared_dir: Path, monkeypatch: pytest.MonkeyPatch, retired_shape: str
) -> None:
    cloud = Cloud(prepared_dir, monkeypatch)
    cloud.phase = 2
    stopped = cloud.tasks()
    cloud.phase = 0

    def tasks(**_kwargs: Any) -> dict[str, Any]:
        response = stopped if cloud.phase >= 3 else cloud.tasks()
        response["tasks"][0]["containerInstanceArn"] = "host-smoke"
        return response

    cloud.clients["ecs"].describe_tasks.side_effect = tasks
    cloud.clients["ecs"].describe_container_instances.return_value = {
        "containerInstances": [
            {
                "containerInstanceArn": "host-smoke",
                "ec2InstanceId": "i-smoke",
                "attributes": [{"name": "ecs.gpu-driver-version", "value": "580.159.03"}],
            }
        ]
    }

    def hosts(**_kwargs: Any) -> dict[str, Any]:
        instance: dict[str, Any] = {
            "InstanceId": "i-smoke",
            "ImageId": "ami-smoke",
            "State": {"Name": "running"},
            "VpcId": "vpc-smoke",
        }
        if cloud.phase >= 3:
            del instance["VpcId"]
            instance["State"] = {"Name": "terminated"}
            if retired_shape == "live-missing-vpc":
                instance["State"] = {"Name": "running"}
            elif retired_shape == "foreign-vpc":
                instance["VpcId"] = "vpc-foreign"
            elif retired_shape == "foreign-instance":
                instance["InstanceId"] = "i-foreign"
        return {"Reservations": [{"Instances": [instance]}]}

    cloud.clients["ec2"].describe_instances.side_effect = hosts
    observer = Observer(prepared_dir, 30)
    summary = observer.run()
    retired = retired_shape == "missing-vpc"
    assert summary["stopReason"] == ("terminal-and-drained" if retired else "identity-mismatch")
    assert summary["evidenceStatus"] == ("captured" if retired else "incomplete")
    assert summary["physicalDrainObserved"] is retired
