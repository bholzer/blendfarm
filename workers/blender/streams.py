"""Shared bounded byte copying for object downloads and archive extraction."""

from __future__ import annotations

import hashlib
from collections.abc import Callable
from typing import BinaryIO, Protocol

from workers.blender.models import IO_CHUNK_BYTES, Outcome, WorkerError


class ByteReader(Protocol):
    def read(self, size: int = -1) -> bytes: ...


def copy_stream(
    reader: ByteReader, writer: BinaryIO, limit: int, check: Callable[[], None]
) -> tuple[int, str]:
    count = 0
    digest = hashlib.sha256()
    while chunk := reader.read(IO_CHUNK_BYTES):
        check()
        count += len(chunk)
        if count > limit:
            raise WorkerError(Outcome.RESOURCE_EXHAUSTED, "Byte stream exceeds configured limit")
        writer.write(chunk)
        digest.update(chunk)
    return count, digest.hexdigest()
