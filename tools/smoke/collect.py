"""Validate the one-frame artifact, provider identity, claim, and exact version."""

import json
from io import BytesIO
from typing import Any

from PIL import Image

from workers.contracts import validate_document

from .common import PROFILES, checksum, client, read_json, save_json
from .run import verify_submission

MAX_EVIDENCE_BYTES = 10 * 1024 * 1024
EXPECTED_SIZE = (320, 180)


def object_bytes(s3: Any, pointer: dict[str, Any]) -> bytes:
    response = s3.get_object(
        Bucket=pointer["bucket"], Key=pointer["key"], VersionId=pointer["versionId"]
    )
    content = response["Body"].read(MAX_EVIDENCE_BYTES + 1)
    if len(content) > MAX_EVIDENCE_BYTES:
        raise ValueError("Smoke artifact exceeds evidence size limit")
    if checksum(content) != pointer["sha256"] or len(content) != pointer["bytes"]:
        raise ValueError("Artifact checksum/length differs from immutable pointer")
    return bytes(content)


def validate_frame(frame: dict[str, Any], request: dict[str, Any], job_id: str) -> None:
    validate_document("frame-manifest", frame)
    for key in ("installationId", "runId", "taskId", "attempt", "configDigest"):
        if frame[key] != request[key]:
            raise ValueError(f"Frame {key} differs from submitted request")
    if frame["frame"] != 1 or frame["batchJobId"] != job_id:
        raise ValueError("Unexpected frame or provider execution")
    backend = frame.get("actualDevice", {}).get("backend")
    expected = "CPU" if request["devicePolicy"] == "CPU" else "OPTIX"
    if backend != expected:
        raise ValueError(f"Expected actual {expected} backend, received {backend}")


def frame_manifest(s3: Any, bucket: str, prefix: str) -> dict[str, Any]:
    listing = s3.list_objects_v2(Bucket=bucket, Prefix=prefix, MaxKeys=100)
    if listing.get("IsTruncated"):
        raise ValueError("Unexpectedly large smoke artifact inventory")
    candidates = [
        entry["Key"]
        for entry in listing.get("Contents", [])
        if "/manifests/frame-" in entry["Key"] and entry["Key"].endswith(".json")
    ]
    if len(candidates) != 1:
        raise ValueError("Expected exactly one published frame manifest")
    result = s3.get_object(Bucket=bucket, Key=candidates[0])
    data = result["Body"].read(MAX_EVIDENCE_BYTES + 1)
    if len(data) > MAX_EVIDENCE_BYTES:
        raise ValueError("Manifest too large")
    manifest = json.loads(data)
    if not isinstance(manifest, dict):
        raise ValueError("Frame manifest must be an object")
    return manifest


def verify_claim(region: str, table: str, request: dict[str, Any], frame: dict[str, Any]) -> None:
    response = client("dynamodb", region).get_item(
        TableName=table,
        ConsistentRead=True,
        Key={
            "PK": {"S": f"I#{request['installationId']}#RUN#{request['runId']}"},
            "SK": {"S": f"TASK#{request['taskId']}#ATTEMPT#{request['attempt']}"},
        },
    )
    claim = response["Item"]
    if claim.get("winnerBatchJobId", {}).get("S") != frame["batchJobId"]:
        raise ValueError("Artifact provider differs from coordination winner")
    if claim.get("winnerExecutionId", {}).get("S") != frame.get("executionId"):
        raise ValueError("Artifact execution differs from coordination winner")


def validate_png(content: bytes) -> None:
    with Image.open(BytesIO(content)) as image:
        if image.format != "PNG" or image.size != EXPECTED_SIZE:
            raise ValueError("Expected a PNG with the nondefault 320x180 resolution")
        image.verify()
    # PNG verify checks container integrity; decoding additionally catches corrupt pixel streams.
    with Image.open(BytesIO(content)) as image:
        image.load()


def provider_evidence(batch: Any, state: dict[str, Any]) -> dict[str, Any]:
    jobs = batch.describe_jobs(jobs=[state["jobId"]])["jobs"]
    if len(jobs) != 1 or jobs[0].get("jobId") != state["jobId"]:
        raise ValueError("Expected exactly the recorded provider execution")
    job = dict(jobs[0])
    verify_submission(job, state["submission"])
    image_key = PROFILES[state["profile"]][2]
    if job.get("container", {}).get("image") != state["stack"][image_key]:
        raise ValueError("Provider execution image differs from the pinned candidate")
    return job


def collect(args: Any) -> None:
    state = read_json(args.work_dir / "state.json")
    request = read_json(args.work_dir / "request.json")
    stack = state["stack"]
    job = provider_evidence(client("batch", state["region"]), state)
    save_json(args.work_dir / "batch-job.json", job)
    s3 = client("s3", state["region"])
    prefix = (
        f"installations/{request['installationId']}/attempts/{request['runId']}/"
        f"{request['taskId']}/{request['attempt']}/{state['jobId']}/"
    )
    frame = frame_manifest(s3, stack["DataBucket"], prefix)
    validate_frame(frame, request, state["jobId"])
    verify_claim(state["region"], stack["CoordinationTable"], request, frame)
    pointer = frame["artifacts"][0]
    if pointer["bucket"] != stack["DataBucket"] or not pointer["key"].startswith(prefix):
        raise ValueError("Artifact outside the submitted physical attempt prefix")
    content = object_bytes(s3, pointer)
    validate_png(content)
    (args.work_dir / "frame-000001.png").write_bytes(content)
    save_json(args.work_dir / "frame-manifest.json", frame)
    stream = job.get("container", {}).get("logStreamName")
    if stream:
        logs = client("logs", state["region"]).get_log_events(
            logGroupName=stack["WorkerLogGroup"],
            logStreamName=stream,
            startFromHead=True,
            limit=1000,
        )
        save_json(args.work_dir / "logs-first-1000.json", logs)
    outcome = (
        "Successful one-frame execution"
        if job["status"] == "SUCCEEDED"
        else "Partial artifact only"
    )
    print(
        f"{outcome}; Batch {job['status']}. "
        "Cold-pull/public-IP and clean drain evidence still required."
    )
