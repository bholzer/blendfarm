"""Smoke workflow values and local evidence journal."""

import hashlib
import json
import os
from pathlib import Path
from typing import Any, Literal

import boto3
from botocore.config import Config

PROFILES = {
    "utility": ("FargateQueueArn", "UtilityDefinitionArn", "CpuImageUri", "CPU"),
    "cpu": ("FargateQueueArn", "CpuDefinitionArn", "CpuImageUri", "CPU"),
    "gpu-spot": ("GpuSpotQueueArn", "GpuDefinitionArn", "GpuImageUri", "OPTIX"),
    "gpu-ondemand": ("GpuOnDemandQueueArn", "GpuDefinitionArn", "GpuImageUri", "OPTIX"),
}
RUNTIME_SECONDS = 300
JOB_TIMEOUT_SECONDS = 600
WAIT_SECONDS = 1800
TERMINAL = {"SUCCEEDED", "FAILED"}


def client(service: Literal["s3", "dynamodb", "batch", "ec2", "ecs", "logs"], region: str) -> Any:
    """One attempt is deliberate: SubmitJob is not idempotent."""
    return boto3.client(
        service,
        region_name=region,
        config=Config(retries={"total_max_attempts": 1}, connect_timeout=10, read_timeout=30),
    )


def read_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as stream:
        value = json.load(stream)
    if not isinstance(value, dict):
        raise ValueError(f"Expected JSON object: {path}")
    return value


def save_json(path: Path, value: dict[str, Any]) -> None:
    """Atomic replace plus fsync keeps ambiguous submission status on disk."""
    temporary = path.with_suffix(".tmp")
    with temporary.open("w", encoding="utf-8") as stream:
        json.dump(value, stream, indent=2, default=str)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())
    temporary.replace(path)


def outputs(path: Path) -> dict[str, str]:
    document = read_json(path)
    entries = document["Stacks"][0]["Outputs"]
    return {entry["OutputKey"]: entry["OutputValue"] for entry in entries}


def checksum(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()
