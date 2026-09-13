"""Validated worker configuration and stable process outcomes."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum
from typing import Any, cast

from workers.contracts import load_task_request

CANDIDATE_BLENDER_VERSION = "4.5.3"
MAX_MANIFEST_BYTES = 1024 * 1024
IO_CHUNK_BYTES = 1024 * 1024


class Outcome(IntEnum):
    """Exit codes are part of worker protocol v1, independent of Batch status."""

    SUCCESS = 0
    DUPLICATE_EXECUTION = 10
    CANCELLED = 20
    INVALID_SCENE = 30
    INCOMPATIBLE_RUNTIME = 31
    RESOURCE_EXHAUSTED = 32
    TRANSIENT_IO = 40
    RENDER_FAILED = 50
    INTERNAL_WORKER_ERROR = 70


class WorkerError(Exception):
    """An actionable worker failure, suitable for a structured summary."""

    def __init__(self, outcome: Outcome, message: str) -> None:
        super().__init__(message)
        self.outcome = outcome


@dataclass(frozen=True)
class ObjectRef:
    bucket: str
    key: str
    version_id: str
    sha256: str

    def to_wire(self) -> dict[str, str]:
        return {
            "bucket": self.bucket,
            "key": self.key,
            "versionId": self.version_id,
            "sha256": self.sha256,
        }


@dataclass(frozen=True)
class RenderSettings:
    resolution_x: int
    resolution_y: int
    resolution_percentage: int
    samples: int
    format: str

    @property
    def dimensions(self) -> tuple[int, int]:
        percentage = self.resolution_percentage
        return (
            max(1, self.resolution_x * percentage // 100),
            max(1, self.resolution_y * percentage // 100),
        )


@dataclass(frozen=True)
class Limits:
    runtime_seconds: int
    scratch_bytes: int
    max_expanded_source_bytes: int


@dataclass(frozen=True)
class TaskRequest:
    document: dict[str, Any]
    source: ObjectRef
    render: RenderSettings
    limits: Limits

    @classmethod
    def from_bytes(cls, data: bytes) -> TaskRequest:
        document = normalize_integer_fields(load_task_request(data))
        source = document["source"]
        render = document["render"]
        limits = document["limits"]
        return cls(
            document=document,
            source=ObjectRef(
                source["bucket"], source["key"], source["versionId"], source["sha256"]
            ),
            render=RenderSettings(
                render["resolutionX"],
                render["resolutionY"],
                render["resolutionPercentage"],
                render["samples"],
                render["format"],
            ),
            limits=Limits(
                limits["runtimeSeconds"], limits["scratchBytes"], limits["maxExpandedSourceBytes"]
            ),
        )

    @property
    def frames(self) -> list[int]:
        return cast("list[int]", self.document["frames"])

    @property
    def installation_id(self) -> str:
        return cast("str", self.document["installationId"])

    @property
    def coordination_key(self) -> dict[str, str]:
        return {
            "PK": f"I#{self.installation_id}#RUN#{self.document['runId']}",
            "SK": f"TASK#{self.document['taskId']}#ATTEMPT#{self.document['attempt']}",
        }

    def attempt_prefix(self, batch_job_id: str) -> str:
        return (
            f"installations/{self.installation_id}/attempts/{self.document['runId']}/"
            f"{self.document['taskId']}/{self.document['attempt']}/{batch_job_id}"
        )

    def identity(self, batch_job_id: str, execution_id: str) -> dict[str, Any]:
        names = ("schemaVersion", "installationId", "runId", "taskId", "attempt", "configDigest")
        return {
            **{name: self.document[name] for name in names},
            "batchJobId": batch_job_id,
            "executionId": execution_id,
        }


def normalize_integer_fields(document: dict[str, Any]) -> dict[str, Any]:
    """JSON Schema integer includes 1.0 and 1e0; preserve one Python wire identity."""
    for field in ("schemaVersion", "attempt"):
        document[field] = int(document[field])
    document["frames"] = [int(frame) for frame in document["frames"]]
    for field in ("resolutionX", "resolutionY", "resolutionPercentage", "samples"):
        document["render"][field] = int(document["render"][field])
    for field in ("runtimeSeconds", "scratchBytes", "maxExpandedSourceBytes"):
        document["limits"][field] = int(document["limits"][field])
    if "bytes" in document["source"]:
        document["source"]["bytes"] = int(document["source"]["bytes"])
    return document
