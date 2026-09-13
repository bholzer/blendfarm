from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING
from unittest.mock import MagicMock

import pytest
from botocore.stub import Stubber

from workers.blender.coordination import ClaimIdentity, Coordination
from workers.blender.models import Outcome, TaskRequest, WorkerError
from workers.blender.storage import Storage
from workers.blender.worker import Worker, WorkerPaths

if TYPE_CHECKING:
    from types_boto3_dynamodb import DynamoDBClient


def test_claim_requires_precreated_eligible_unrevoked_record(
    dynamodb: DynamoDBClient, task_request: TaskRequest
) -> None:
    coordination = Coordination(
        dynamodb, task_request, ClaimIdentity("coordination", "job-a", "execution-a")
    )
    captured = MagicMock()
    dynamodb.meta.events.register("before-parameter-build.dynamodb.UpdateItem", captured)
    with Stubber(dynamodb) as stubber:
        stubber.add_response("update_item", {})
        coordination.claim()
    parameters = captured.call_args.kwargs["params"]
    assert "attribute_exists(PK)" in parameters["ConditionExpression"]
    assert "attribute_not_exists(winnerBatchJobId)" in parameters["ConditionExpression"]
    assert "eligible = :true AND revoked = :false" in parameters["ConditionExpression"]
    assert "configDigest = :digest" in parameters["ConditionExpression"]
    assert parameters["Key"] == {
        key: {"S": value} for key, value in task_request.coordination_key.items()
    }


def test_duplicate_exits_before_scene_download(
    dynamodb: DynamoDBClient, task_request: TaskRequest, tmp_path: Path
) -> None:
    coordination = Coordination(
        dynamodb, task_request, ClaimIdentity("coordination", "loser", "exec-loser")
    )
    storage = MagicMock(spec=Storage)
    with Stubber(dynamodb) as stubber:
        stubber.add_client_error(
            "update_item", service_error_code="ConditionalCheckFailedException"
        )
        stubber.add_response(
            "get_item",
            {
                "Item": {
                    "eligible": {"BOOL": True},
                    "revoked": {"BOOL": False},
                    "winnerBatchJobId": {"S": "winner"},
                    "winnerExecutionId": {"S": "exec-winner"},
                    "configDigest": {"S": task_request.document["configDigest"]},
                }
            },
        )
        with pytest.raises(WorkerError) as failure:
            Worker(
                task_request, storage, coordination, WorkerPaths(tmp_path, "/missing-blender")
            ).run()
    assert failure.value.outcome == Outcome.DUPLICATE_EXECUTION
    storage.download.assert_not_called()
    storage.upload_json.assert_not_called()


def test_revoked_heartbeat_stops_before_next_frame(
    dynamodb: DynamoDBClient, task_request: TaskRequest
) -> None:
    coordination = Coordination(
        dynamodb, task_request, ClaimIdentity("coordination", "job-a", "execution-a")
    )
    with Stubber(dynamodb) as stubber:
        stubber.add_client_error(
            "update_item", service_error_code="ConditionalCheckFailedException"
        )
        with pytest.raises(WorkerError) as failure:
            coordination.heartbeat()
    assert failure.value.outcome == Outcome.CANCELLED
    assert coordination.revoked.is_set()


def test_ambiguous_claim_response_accepts_only_same_execution(
    dynamodb: DynamoDBClient, task_request: TaskRequest
) -> None:
    coordination = Coordination(
        dynamodb, task_request, ClaimIdentity("coordination", "job-a", "execution-a")
    )
    with Stubber(dynamodb) as stubber:
        stubber.add_client_error(
            "update_item", service_error_code="ConditionalCheckFailedException"
        )
        stubber.add_response(
            "get_item",
            {
                "Item": {
                    "eligible": {"BOOL": True},
                    "revoked": {"BOOL": False},
                    "winnerBatchJobId": {"S": "job-a"},
                    "winnerExecutionId": {"S": "execution-a"},
                    "configDigest": {"S": task_request.document["configDigest"]},
                }
            },
        )
        coordination.claim()
