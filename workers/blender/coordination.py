"""Conditional winner claims. Heartbeat age never permits stealing ownership."""

from __future__ import annotations

import time
from dataclasses import dataclass
from threading import Event, Thread
from typing import TYPE_CHECKING

from botocore.exceptions import BotoCoreError, ClientError

if TYPE_CHECKING:
    from types_boto3_dynamodb import DynamoDBClient
    from types_boto3_dynamodb.type_defs import AttributeValueTypeDef

from workers.blender.logging import log
from workers.blender.models import Outcome, TaskRequest, WorkerError


@dataclass(frozen=True)
class ClaimIdentity:
    table: str
    batch_job_id: str
    execution_id: str


class Coordination:
    def __init__(
        self, client: DynamoDBClient, request: TaskRequest, identity: ClaimIdentity
    ) -> None:
        self.client = client
        self.request = request
        self.identity = identity
        self.phase = "STARTING"
        self.frame: int | None = None
        self.stopped = Event()
        self.revoked = Event()
        self.thread: Thread | None = None

    @property
    def key(self) -> dict[str, AttributeValueTypeDef]:
        return {name: {"S": value} for name, value in self.request.coordination_key.items()}

    def claim(self) -> None:
        values: dict[str, AttributeValueTypeDef] = {
            ":true": {"BOOL": True},
            ":false": {"BOOL": False},
            ":job": {"S": self.identity.batch_job_id},
            ":execution": {"S": self.identity.execution_id},
            ":now": {"N": str(int(time.time()))},
            ":digest": {"S": self.request.document["configDigest"]},
        }
        try:
            self.client.update_item(
                TableName=self.identity.table,
                Key=self.key,
                ConditionExpression=(
                    "attribute_exists(PK) AND eligible = :true AND revoked = :false "
                    "AND configDigest = :digest AND attribute_not_exists(winnerBatchJobId)"
                ),
                UpdateExpression=(
                    "SET winnerBatchJobId = :job, winnerExecutionId = :execution, "
                    "claimedAt = :now, heartbeatAt = :now"
                ),
                ExpressionAttributeValues=values,
            )
        except ClientError as error:
            if error.response["Error"]["Code"] != "ConditionalCheckFailedException":
                raise
            self._check_existing_claim()

    def _check_existing_claim(self) -> None:
        item = self.client.get_item(
            TableName=self.identity.table, Key=self.key, ConsistentRead=True
        ).get("Item", {})
        if not item.get("eligible", {}).get("BOOL") or item.get("revoked", {}).get("BOOL", True):
            raise WorkerError(Outcome.CANCELLED, "Attempt is absent, ineligible, or revoked")
        # A second wrapper in the same physical job must not become a second useful process.
        owned = (
            item.get("winnerBatchJobId", {}).get("S") == self.identity.batch_job_id
            and item.get("winnerExecutionId", {}).get("S") == self.identity.execution_id
            and item.get("configDigest", {}).get("S") == self.request.document["configDigest"]
        )
        if not owned:
            raise WorkerError(Outcome.DUPLICATE_EXECUTION, "Another execution owns this attempt")

    def heartbeat(self) -> None:
        try:
            self.client.update_item(
                TableName=self.identity.table,
                Key=self.key,
                ConditionExpression=(
                    "eligible = :true AND revoked = :false AND winnerBatchJobId = :job "
                    "AND winnerExecutionId = :execution"
                ),
                UpdateExpression=(
                    "SET heartbeatAt = :now, currentPhase = :phase, currentFrame = :frame"
                ),
                ExpressionAttributeValues={
                    ":true": {"BOOL": True},
                    ":false": {"BOOL": False},
                    ":job": {"S": self.identity.batch_job_id},
                    ":execution": {"S": self.identity.execution_id},
                    ":now": {"N": str(int(time.time()))},
                    ":phase": {"S": self.phase},
                    ":frame": {"N": str(self.frame)} if self.frame is not None else {"NULL": True},
                },
            )
        except ClientError as error:
            if error.response["Error"]["Code"] == "ConditionalCheckFailedException":
                self.revoked.set()
                raise WorkerError(Outcome.CANCELLED, "Attempt ownership was revoked") from error
            raise

    def start(self) -> None:
        self.thread = Thread(
            target=self._heartbeat_loop, name="coordination-heartbeat", daemon=True
        )
        self.thread.start()

    def _heartbeat_loop(self) -> None:
        while not self.stopped.wait(60):
            try:
                self.heartbeat()
            except WorkerError:
                return
            except (ClientError, BotoCoreError) as error:
                log("heartbeat_failed", errorType=type(error).__name__)
                # A synchronous ownership check is mandatory before every next frame.

    def close(self) -> None:
        self.stopped.set()
        if self.thread is not None:
            self.thread.join(timeout=1)
