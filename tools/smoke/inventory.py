"""Read-only inventories of the dedicated smoke VPC and queues."""

from datetime import UTC, datetime
from typing import Any

from .common import client, read_json, save_json

ACTIVE_STATUSES = ("SUBMITTED", "PENDING", "RUNNABLE", "STARTING", "RUNNING")


def network_inventory(region: str, stack: dict[str, Any]) -> dict[str, Any]:
    ec2 = client("ec2", region)
    filters = [{"Name": "vpc-id", "Values": [stack["WorkerVpcId"]]}]
    result = {
        "capturedAt": datetime.now(UTC).isoformat(),
        "vpcId": stack["WorkerVpcId"],
        "interfaces": ec2.describe_network_interfaces(Filters=filters),
        "instances": ec2.describe_instances(Filters=filters),
        "subnets": ec2.describe_subnets(Filters=filters),
        "routes": ec2.describe_route_tables(Filters=filters),
        "endpoints": ec2.describe_vpc_endpoints(Filters=filters),
        "securityGroups": ec2.describe_security_groups(Filters=filters),
        "natGateways": ec2.describe_nat_gateways(Filter=filters),
    }
    for section in result.values():
        if isinstance(section, dict) and section.get("NextToken"):
            raise RuntimeError(
                "Smoke inventory exceeded one page; inspect manually before claiming drain"
            )
    return result


def active_jobs(region: str, stack: dict[str, Any]) -> list[dict[str, Any]]:
    batch = client("batch", region)
    jobs = []
    for queue in ("FargateQueueArn", "GpuSpotQueueArn", "GpuOnDemandQueueArn"):
        for status in ACTIVE_STATUSES:
            page = batch.list_jobs(jobQueue=stack[queue], jobStatus=status, maxResults=100)
            if page.get("nextToken"):
                raise RuntimeError("More than 100 queue jobs: smoke inventory is incomplete")
            jobs.extend(page["jobSummaryList"])
    return jobs


def inventory(args: Any) -> None:
    state = read_json(args.work_dir / "state.json")
    result = network_inventory(state["region"], state["stack"])
    result["activeJobs"] = active_jobs(state["region"], state["stack"])
    result["retainedResources"] = {
        key: state["stack"][key] for key in ("DataBucket", "CoordinationTable", "WorkerLogGroup")
    }
    result["unresolvedSubmission"] = state["status"] in {
        "SUBMITTING",
        "SUBMISSION_UNKNOWN",
        "STOPPING",
    }
    save_json(args.work_dir / "inventory.json", result)
    print(
        "Inventory saved. Review active jobs, instances, ENIs/public addresses, "
        "and unresolved submission before teardown."
    )
