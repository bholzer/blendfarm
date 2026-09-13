"""One supervised Blender process per frame chunk, with bounded scratch checks."""

from __future__ import annotations

import json
import os
import selectors
import signal
import subprocess
import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any, BinaryIO

from PIL import Image, UnidentifiedImageError

from workers.blender.logging import log
from workers.blender.models import Outcome, WorkerError

MAX_EVENT_BYTES = 16_384
MAX_IMAGE_PIXELS = 64_000_000


def blender_command(binary: str, config: Path, event_fd: int) -> list[str]:
    return [
        binary,
        "--background",
        "--factory-startup",
        "--disable-autoexec",
        "--python-exit-code",
        "50",
        "--python",
        str(Path(__file__).with_name("driver.py")),
        "--",
        "--config",
        str(config),
        "--event-fd",
        str(event_fd),
    ]


def forward_logs(stream: BinaryIO) -> None:
    for line in iter(lambda: stream.readline(4096), b""):
        log("blender_stdout", text=line.decode("utf-8", errors="replace").rstrip())


class BlenderSession:
    def __init__(self, binary: str, config: Path, check: Callable[[], None]) -> None:
        self.check = check
        self.buffer = b""
        read_fd, write_fd = os.pipe()
        self.selector = selectors.DefaultSelector()
        try:
            self.process = subprocess.Popen(  # noqa: S603 - fixed trusted script and argument array.
                blender_command(binary, config, write_fd),
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                start_new_session=True,
                pass_fds=(write_fd,),
            )
        except OSError as error:
            os.close(read_fd)
            self.selector.close()
            raise WorkerError(
                Outcome.INCOMPATIBLE_RUNTIME, "Cannot execute pinned Blender binary"
            ) from error
        finally:
            os.close(write_fd)
        self.read_fd = read_fd
        self.selector.register(read_fd, selectors.EVENT_READ)
        if self.process.stdout is not None:
            threading.Thread(target=forward_logs, args=(self.process.stdout,), daemon=True).start()

    def event(self) -> dict[str, Any]:
        while True:
            self.check()
            if b"\n" in self.buffer:
                line, self.buffer = self.buffer.split(b"\n", 1)
                return self._decode_event(line)
            if self.selector.select(timeout=0.25):
                chunk = os.read(self.read_fd, MAX_EVENT_BYTES)
                if not chunk:
                    raise WorkerError(
                        Outcome.RENDER_FAILED, "Blender exited before expected driver event"
                    )
                self.buffer += chunk
                if len(self.buffer) > MAX_EVENT_BYTES:
                    raise WorkerError(
                        Outcome.INTERNAL_WORKER_ERROR, "Driver event exceeds protocol bound"
                    )

    @staticmethod
    def _decode_event(line: bytes) -> dict[str, Any]:
        value: dict[str, Any] = json.loads(line)
        if value.get("event") == "ERROR":
            code = value.get("code", "RENDER_FAILED")
            raise WorkerError(Outcome[code], str(value.get("message", "Blender driver failed")))
        return value

    def render(self, frame: int) -> dict[str, Any]:
        self.check()
        if self.process.stdin is None:
            raise WorkerError(Outcome.INTERNAL_WORKER_ERROR, "Missing Blender command pipe")
        try:
            self.process.stdin.write(
                json.dumps({"action": "RENDER", "frame": frame}).encode() + b"\n"
            )
            self.process.stdin.flush()
        except BrokenPipeError as error:
            raise WorkerError(Outcome.RENDER_FAILED, "Blender closed its command pipe") from error
        event = self.event()
        if event.get("event") != "FRAME_READY" or event.get("frame") != frame:
            raise WorkerError(Outcome.INTERNAL_WORKER_ERROR, "Unexpected driver frame event")
        return event

    def finish(self) -> None:
        if self.process.stdin is not None:
            self.process.stdin.close()
        try:
            code = self.process.wait(timeout=10)
        except subprocess.TimeoutExpired as error:
            raise WorkerError(
                Outcome.RENDER_FAILED, "Blender did not finish after completed frames"
            ) from error
        if code != 0:
            raise WorkerError(Outcome.RENDER_FAILED, f"Blender exited with code {code}")

    def close(self) -> None:
        if self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)
                self.process.wait(timeout=5)
        self.selector.close()
        os.close(self.read_fd)
        if self.process.stdin is not None:
            self.process.stdin.close()
        if self.process.stdout is not None:
            self.process.stdout.close()


def validate_png(path: Path, dimensions: tuple[int, int]) -> None:
    if not path.is_file() or path.is_symlink() or path.stat().st_size <= 0:
        raise WorkerError(Outcome.RENDER_FAILED, "Expected primary PNG is absent or empty")
    if dimensions[0] * dimensions[1] > MAX_IMAGE_PIXELS:
        raise WorkerError(
            Outcome.RESOURCE_EXHAUSTED, "PNG exceeds current validated pixel envelope"
        )
    try:
        with Image.open(path) as image:
            if image.format != "PNG" or image.size != dimensions:
                raise WorkerError(
                    Outcome.RENDER_FAILED, "PNG format or dimensions differ from frozen settings"
                )
            image.verify()
        # verify() checks chunk CRCs but does not decode IDAT pixels.
        # The explicit pixel cap keeps a second full decode within the worker RAM envelope.
        with Image.open(path) as image:
            image.load()
    except (Image.DecompressionBombError, MemoryError) as error:
        raise WorkerError(
            Outcome.RESOURCE_EXHAUSTED, "PNG decode exceeds memory envelope"
        ) from error
    except (OSError, UnidentifiedImageError, SyntaxError) as error:
        raise WorkerError(Outcome.RENDER_FAILED, "PNG integrity verification failed") from error
