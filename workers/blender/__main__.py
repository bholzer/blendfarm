"""AWS Batch entry point; accepts only an immutable, checksum-pinned S3 request."""

from __future__ import annotations

import argparse
import os
import re
import tempfile
import uuid
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from workers.blender.aws_errors import classify_aws_error
from workers.blender.coordination import ClaimIdentity, Coordination
from workers.blender.logging import log
from workers.blender.models import MAX_MANIFEST_BYTES, ObjectRef, Outcome, TaskRequest, WorkerError
from workers.blender.storage import Storage
from workers.blender.worker import Worker, WorkerPaths
from workers.contracts import ContractValidationError


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag, variable in (
        ("bucket", "BUCKET"),
        ("key", "KEY"),
        ("version", "VERSION_ID"),
        ("sha256", "SHA256"),
    ):
        default = os.environ.get(f"BLENDFARM_MANIFEST_{variable}")
        parser.add_argument(f"--manifest-{flag}", default=default, required=not default)
    return parser.parse_args()


def environment(name: str, fallback: str | None = None) -> str:
    value = os.environ.get(name) or (os.environ.get(fallback) if fallback else None)
    if not value:
        raise WorkerError(
            Outcome.INCOMPATIBLE_RUNTIME, f"Required environment variable {name} is absent"
        )
    return value


def validate_namespace(request: TaskRequest, pointer: ObjectRef, installation_id: str) -> None:
    prefix = f"installations/{installation_id}/"
    if request.installation_id != installation_id or not pointer.key.startswith(
        f"{prefix}control/"
    ):
        raise WorkerError(Outcome.INVALID_SCENE, "Request does not belong to this installation")
    if request.source.bucket != pointer.bucket or not request.source.key.startswith(
        f"{prefix}inputs/"
    ):
        raise WorkerError(Outcome.INVALID_SCENE, "Source is outside installation input namespace")


def execute(pointer: ObjectRef, root: Path) -> Outcome:
    installation = environment("BLENDFARM_INSTALLATION_ID")
    batch_job_id = environment("AWS_BATCH_JOB_ID")
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,128}", batch_job_id):
        raise WorkerError(Outcome.INCOMPATIBLE_RUNTIME, "Invalid Batch physical job identifier")
    config = Config(
        region_name=environment("AWS_REGION", "AWS_DEFAULT_REGION"),
        connect_timeout=5,
        read_timeout=10,
        retries={"mode": "standard", "total_max_attempts": 2},
    )
    storage = Storage(boto3.client("s3", config=config))
    target = root / "request.json"
    storage.download(pointer, target, MAX_MANIFEST_BYTES, lambda: None)
    request = TaskRequest.from_bytes(target.read_bytes())
    validate_namespace(request, pointer, installation)
    identity = ClaimIdentity(
        environment("BF_COORDINATION_TABLE", "BLENDFARM_COORDINATION_TABLE"),
        batch_job_id,
        str(uuid.uuid4()),
    )
    coordination = Coordination(boto3.client("dynamodb", config=config), request, identity)
    return Worker(
        request,
        storage,
        coordination,
        WorkerPaths(root, os.environ.get("BLENDER_BIN", "/opt/blender/blender")),
    ).run()


def main() -> int:
    options = arguments()
    try:
        pointer = ObjectRef(
            options.manifest_bucket,
            options.manifest_key,
            options.manifest_version,
            options.manifest_sha256,
        )
        if not re.fullmatch(r"[0-9a-f]{64}", pointer.sha256) or pointer.version_id in {"", "null"}:
            raise WorkerError(
                Outcome.INVALID_SCENE, "Manifest needs exact object version and SHA-256"
            )
        scratch = Path(os.environ.get("BF_SCRATCH_ROOT", "/scratch"))
        scratch.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(prefix="blendfarm-", dir=scratch) as temporary:
            return int(execute(pointer, Path(temporary)))
    except WorkerError as error:
        log("worker_outcome", outcome=error.outcome.name, message=str(error))
        return int(error.outcome)
    except ContractValidationError as error:
        log("worker_outcome", outcome="INVALID_SCENE", message=str(error))
        return int(Outcome.INVALID_SCENE)
    except (BotoCoreError, ClientError) as error:
        failure = classify_aws_error(error)
        log("worker_outcome", outcome=failure.outcome.name, message=str(failure))
        return int(failure.outcome)


if __name__ == "__main__":
    raise SystemExit(main())
