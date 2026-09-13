"""No-network fixtures for worker contracts and AWS client boundary tests."""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

import boto3
import pytest

from workers.blender.models import TaskRequest

if TYPE_CHECKING:
    from types_boto3_dynamodb import DynamoDBClient
    from types_boto3_s3 import S3Client


@pytest.fixture
def document() -> dict[str, Any]:
    path = (
        Path(__file__).resolve().parents[3]
        / "packages/contracts/fixtures/render-task-request.valid.json"
    )
    value: dict[str, Any] = json.loads(path.read_bytes())
    value["devicePolicy"] = "CPU"
    value["frames"] = [1]
    value["render"].update(resolutionX=320, resolutionY=180, resolutionPercentage=100)
    return value


@pytest.fixture
def task_request(document: dict[str, Any]) -> TaskRequest:
    return TaskRequest.from_bytes(json.dumps(document).encode())


@pytest.fixture
def s3() -> S3Client:
    return boto3.client(
        "s3",
        region_name="us-east-2",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",  # noqa: S106 - inert Stubber credentials.
    )


@pytest.fixture
def dynamodb() -> DynamoDBClient:
    return boto3.client(
        "dynamodb",
        region_name="us-east-2",
        aws_access_key_id="testing",
        aws_secret_access_key="testing",  # noqa: S106 - inert Stubber credentials.
    )
