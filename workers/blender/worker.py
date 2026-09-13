"""Claim, supervise and publish one immutable render task."""

from __future__ import annotations

import json
import signal
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Any

from botocore.exceptions import BotoCoreError, ClientError

from workers.blender.aws_errors import classify_aws_error
from workers.blender.coordination import Coordination
from workers.blender.logging import log
from workers.blender.models import Outcome, TaskRequest, WorkerError
from workers.blender.rendering import BlenderSession, validate_png
from workers.blender.scratch import ScratchBudget, prepare_scene
from workers.blender.storage import Storage
from workers.contracts import validate_document

MAX_SOURCE_BYTES = 20 * 1024**3


@dataclass(frozen=True)
class WorkerPaths:
    root: Path
    blender_binary: str


class RuntimeGuard:
    def __init__(self, request: TaskRequest, coordination: Coordination, root: Path) -> None:
        self.deadline = time.monotonic() + request.limits.runtime_seconds
        self.coordination = coordination
        self.cancelled = Event()
        self.scratch = ScratchBudget(root, request.limits.scratch_bytes)

    def handle_signal(self, _signum: int, _frame: object) -> None:
        self.cancelled.set()

    def check(self) -> None:
        if self.cancelled.is_set() or self.coordination.revoked.is_set():
            raise WorkerError(Outcome.CANCELLED, "Worker terminated or attempt revoked")
        if time.monotonic() >= self.deadline:
            raise WorkerError(
                Outcome.RESOURCE_EXHAUSTED, "Configured worker runtime deadline exceeded"
            )
        self.scratch.check()


class Worker:
    def __init__(
        self, request: TaskRequest, storage: Storage, coordination: Coordination, paths: WorkerPaths
    ) -> None:
        self.request = request
        self.storage = storage
        self.coordination = coordination
        self.paths = paths
        self.guard = RuntimeGuard(request, coordination, paths.root)
        self.frame_manifests: list[dict[str, Any]] = []
        self.actual_device: dict[str, Any] | None = None
        self.prefix = request.attempt_prefix(coordination.identity.batch_job_id)

    def run(self) -> Outcome:
        self.coordination.claim()
        self.coordination.start()
        previous = {
            number: signal.signal(number, self.guard.handle_signal)
            for number in (signal.SIGTERM, signal.SIGINT)
        }
        outcome, message = Outcome.SUCCESS, None
        try:
            self._execute()
        except WorkerError as error:
            outcome, message = error.outcome, str(error)
        except (ClientError, BotoCoreError) as error:
            failure = classify_aws_error(error)
            outcome, message = failure.outcome, str(failure)
        except (OSError, MemoryError) as error:
            outcome, message = (
                Outcome.RESOURCE_EXHAUSTED,
                f"Local I/O failed: {type(error).__name__}",
            )
        except Exception as error:
            outcome, message = (
                Outcome.INTERNAL_WORKER_ERROR,
                f"Worker defect: {type(error).__name__}",
            )
        finally:
            self.coordination.close()
            for number, handler in previous.items():
                signal.signal(number, handler)
        return self._publish_summary(outcome, message)

    def _execute(self) -> None:
        if self.request.render.format != "PNG":
            raise WorkerError(
                Outcome.INCOMPATIBLE_RUNTIME, "M01 supports PNG only; EXR validation is gated"
            )
        self.guard.check()
        self._probe_runtime()
        self.coordination.phase = "DOWNLOADING"
        source = self.paths.root / "source.download"
        downloaded_bytes = self.storage.download(
            self.request.source,
            source,
            min(MAX_SOURCE_BYTES, self.request.limits.scratch_bytes),
            self.guard.check,
        )
        expected_bytes = self.request.document["source"].get("bytes", downloaded_bytes)
        if downloaded_bytes != expected_bytes:
            raise WorkerError(
                Outcome.INVALID_SCENE, "Source byte count differs from immutable request"
            )
        source_root = self.paths.root / "scene"
        scene = prepare_scene(
            source,
            source_root,
            self.request.document["sceneEntry"],
            self.request.limits.max_expanded_source_bytes,
            self.guard.check,
        )
        source.unlink(missing_ok=True)
        self.guard.scratch.check(force=True)
        self._render(scene, source_root)

    def _configuration(self, **fields: Any) -> Path:
        path = self.paths.root / "driver-config.json"
        path.write_text(json.dumps({"request": self.request.document, **fields}), encoding="utf-8")
        return path

    def _probe_runtime(self) -> None:
        self.coordination.phase = "PROBING_RUNTIME"
        config = self._configuration(probe=True)
        session = BlenderSession(self.paths.blender_binary, config, self.guard.check)
        try:
            self._accept_ready(session.event())
            session.finish()
        finally:
            session.close()

    def _accept_ready(self, event: dict[str, Any]) -> None:
        if event.get("event") != "RUNTIME_READY":
            raise WorkerError(Outcome.INTERNAL_WORKER_ERROR, "Missing runtime readiness event")
        actual = event.get("actualDevice", {})
        allowed = {
            "CPU": {"CPU"},
            "OPTIX": {"OPTIX"},
            "OPTIX_WITH_CUDA_FALLBACK": {"OPTIX", "CUDA"},
        }
        if actual.get("backend") not in allowed[self.request.document["devicePolicy"]]:
            raise WorkerError(
                Outcome.INCOMPATIBLE_RUNTIME, "Actual backend violates frozen device policy"
            )
        self.actual_device = actual
        log("runtime_ready", actualDevice=actual)

    def _render(self, scene: Path, source_root: Path) -> None:
        output_root = self.paths.root / "outputs"
        output_root.mkdir()
        config = self._configuration(
            scenePath=str(scene),
            sourceRoot=str(source_root),
            outputRoot=str(output_root),
        )
        session = BlenderSession(self.paths.blender_binary, config, self.guard.check)
        try:
            self._accept_ready(session.event())
            for frame in self.request.frames:
                self._render_frame(session, frame, output_root)
            session.finish()
        finally:
            session.close()

    def _render_frame(self, session: BlenderSession, frame: int, output_root: Path) -> None:
        self.guard.check()
        self.coordination.phase, self.coordination.frame = "RENDERING", frame
        self.coordination.heartbeat()  # Fail closed before authorizing another frame.
        event = session.render(frame)
        path = output_root / f"frame-{frame}.png"
        validate_png(path, self.request.render.dimensions)
        self.guard.check()
        self.coordination.phase = "UPLOADING"
        self._publish_frame(frame, path, float(event["renderSeconds"]))
        path.unlink()

    def _identity(self) -> dict[str, Any]:
        identity = self.coordination.identity
        return self.request.identity(identity.batch_job_id, identity.execution_id)

    def _publish_frame(self, frame: int, path: Path, render_seconds: float) -> None:
        started = time.monotonic()
        artifact = self.storage.upload_file(
            path,
            self.request.source.bucket,
            f"{self.prefix}/frames/{frame:06d}/image.png",
            "image/png",
            self.guard.check,
        )
        width, height = self.request.render.dimensions
        artifact.update(role="primary", contentType="image/png", width=width, height=height)
        document = {
            **self._identity(),
            "frame": frame,
            "artifacts": [artifact],
            "renderSeconds": render_seconds,
            "uploadSeconds": time.monotonic() - started,
            "actualDevice": self.actual_device,
        }
        validate_document("frame-manifest", document)
        self.guard.check()
        reference = self.storage.upload_json(
            document,
            self.request.source.bucket,
            f"{self.prefix}/manifests/frame-{frame}.json",
        )
        self.frame_manifests.append(reference)
        log("frame_published", frame=frame, manifestVersion=reference["versionId"])

    def _publish_summary(self, outcome: Outcome, message: str | None) -> Outcome:
        document = {
            **self._identity(),
            "taskKind": "RENDER",
            "outcome": outcome.name,
            "frameManifests": self.frame_manifests,
        }
        if self.actual_device is not None:
            document["actualDevice"] = self.actual_device
        if message is not None:
            document["error"] = {"code": outcome.name, "message": message}
        try:
            validate_document("task-summary", document)
            self.storage.upload_json(
                document,
                self.request.source.bucket,
                f"{self.prefix}/manifests/task-summary.json",
            )
        except (ClientError, BotoCoreError, ValueError, OSError, WorkerError) as error:
            failure = classify_summary_error(error)
            log("summary_publication_failed", errorType=type(error).__name__, message=str(failure))
            if outcome == Outcome.SUCCESS:
                outcome = failure.outcome
        log(
            "worker_outcome",
            outcome=outcome.name,
            message=message,
            publishedFrames=len(self.frame_manifests),
        )
        return outcome


def classify_summary_error(error: Exception) -> WorkerError:
    if isinstance(error, (ClientError, BotoCoreError)):
        return classify_aws_error(error)
    if isinstance(error, WorkerError):
        return error
    if isinstance(error, OSError):
        return WorkerError(Outcome.RESOURCE_EXHAUSTED, "Local I/O failed while publishing summary")
    return WorkerError(Outcome.INTERNAL_WORKER_ERROR, "Summary violates the worker contract")
