"""Create immutable source/manifest versions and a single eligible attempt."""

import json
import re
import uuid
from pathlib import Path
from typing import Any

from workers.contracts import configuration_digest, validate_document

from .common import (
    JOB_TIMEOUT_SECONDS,
    PROFILES,
    RUNTIME_SECONDS,
    checksum,
    client,
    outputs,
    read_json,
    save_json,
)

MAX_SOURCE_BYTES = 10 * 1024 * 1024


def upload(s3: Any, bucket: str, key: str, content: bytes) -> dict[str, Any]:
    result = s3.put_object(Bucket=bucket, Key=key, Body=content, ServerSideEncryption="AES256")
    version = result.get("VersionId")
    if not version or version == "null":
        raise ValueError("Smoke data bucket must have versioning enabled")
    return {
        "bucket": bucket,
        "key": key,
        "versionId": version,
        "sha256": checksum(content),
        "bytes": len(content),
    }


def request_manifest(settings: dict[str, Any], source: dict[str, Any]) -> dict[str, Any]:
    root = Path(__file__).resolve().parents[2]
    request = read_json(root / "packages/contracts/fixtures/render-task-request.valid.json")
    request.update(
        {
            "installationId": settings["installationId"],
            "runId": settings["runId"],
            "source": source,
            "devicePolicy": settings["device"],
            "blenderVersion": settings["blenderVersion"],
            "sceneEntry": "source.blend",
        }
    )
    request["limits"].update(
        {"runtimeSeconds": RUNTIME_SECONDS, "maxExpandedSourceBytes": MAX_SOURCE_BYTES}
    )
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
    configuration.update({"imageDigest": settings["imageDigest"], "architecture": "X86_64"})
    request["configDigest"] = configuration_digest(configuration)
    validate_document("render-task-request", request)
    return request


def create_coordination(region: str, table: str, request: dict[str, Any], digest: str) -> None:
    item = {
        "PK": {"S": f"I#{request['installationId']}#RUN#{request['runId']}"},
        "SK": {"S": f"TASK#{request['taskId']}#ATTEMPT#{request['attempt']}"},
        "schemaVersion": {"N": "1"},
        "taskKind": {"S": "RENDER"},
        "requestDigest": {"S": f"sha256:{digest}"},
        "configDigest": {"S": request["configDigest"]},
        "admissionToken": {"S": str(uuid.uuid4())},
        "eligible": {"BOOL": True},
        "revoked": {"BOOL": False},
    }
    client("dynamodb", region).put_item(
        TableName=table, Item=item, ConditionExpression="attribute_not_exists(PK)"
    )


def prepare(args: Any) -> None:
    stack = outputs(args.outputs)
    source_bytes = args.scene.read_bytes()
    if len(source_bytes) > MAX_SOURCE_BYTES or not source_bytes.startswith(b"BLENDER"):
        raise ValueError("Use the uncompressed generated .blend fixture, at most 10 MiB")
    args.work_dir.mkdir(parents=True, exist_ok=False)
    queue_key, definition_key, image_key, device = PROFILES[args.profile]
    if not re.fullmatch(
        r"arn:[^:]+:batch:[^:]+:\d{12}:job-definition/[^:]+:\d+", stack[definition_key]
    ):
        raise ValueError("Stack output must identify an exact Batch definition revision")
    settings = {
        "installationId": stack["InstallationId"],
        "runId": f"smoke_{uuid.uuid4().hex}",
        "device": device,
        "blenderVersion": args.blender_version,
        "imageDigest": stack[image_key].split("@", 1)[1],
    }
    prefix = f"installations/{settings['installationId']}"
    s3 = client("s3", args.region)
    source = upload(
        s3, stack["DataBucket"], f"{prefix}/inputs/{settings['runId']}/source.blend", source_bytes
    )
    request = request_manifest(settings, source)
    body = json.dumps(request, separators=(",", ":")).encode()
    pointer = upload(
        s3, stack["DataBucket"], f"{prefix}/control/{settings['runId']}/request.json", body
    )
    create_coordination(args.region, stack["CoordinationTable"], request, pointer["sha256"])
    submission = {
        "jobName": settings["runId"],
        "jobQueue": stack[queue_key],
        "jobDefinition": stack[definition_key],
        "parameters": {
            "manifestBucket": pointer["bucket"],
            "manifestKey": pointer["key"],
            "manifestVersion": pointer["versionId"],
            "manifestSha256": pointer["sha256"],
        },
        "retryStrategy": {"attempts": 1},
        "timeout": {"attemptDurationSeconds": JOB_TIMEOUT_SECONDS},
        "tags": {
            "blendfarm:installation-id": settings["installationId"],
            "blendfarm:request-sha256": pointer["sha256"],
        },
    }
    save_json(args.work_dir / "request.json", request)
    save_json(
        args.work_dir / "state.json",
        {
            "status": "PREPARED",
            "region": args.region,
            "profile": args.profile,
            "stack": stack,
            "submission": submission,
            "manifest": pointer,
        },
    )
    print(f"Prepared one {args.profile} frame. Review {args.work_dir / 'state.json'} before run.")
