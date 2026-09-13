"""Version-pinned, bounded streaming object transfers."""

from __future__ import annotations

import base64
import hashlib
import io
import json
from collections.abc import Callable
from pathlib import Path
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from types_boto3_s3 import S3Client

from workers.blender.models import IO_CHUNK_BYTES, ObjectRef, Outcome, WorkerError
from workers.blender.streams import copy_stream


class Storage:
    def __init__(self, client: S3Client) -> None:
        self.client = client

    def download(
        self, reference: ObjectRef, target: Path, limit: int, check: Callable[[], None]
    ) -> int:
        """Never interpret a multipart ETag as the whole-file digest."""
        response = self.client.get_object(
            Bucket=reference.bucket, Key=reference.key, VersionId=reference.version_id
        )
        body = response["Body"]
        try:
            if response.get("VersionId") != reference.version_id:
                raise WorkerError(Outcome.TRANSIENT_IO, "S3 returned an unexpected object version")
            if response["ContentLength"] > limit:
                raise WorkerError(Outcome.RESOURCE_EXHAUSTED, "Object exceeds transfer limit")
            with target.open("xb") as destination:
                count, digest = copy_stream(body, destination, limit, check)
            if count != response["ContentLength"] or digest != reference.sha256:
                raise WorkerError(Outcome.INVALID_SCENE, "Object byte count or SHA-256 mismatch")
            return count
        finally:
            body.close()

    def upload_file(
        self, path: Path, bucket: str, key: str, content_type: str, check: Callable[[], None]
    ) -> dict[str, Any]:
        digest = file_digest(path, check)
        with GuardedReader(path, check) as source:
            response = self.client.put_object(
                Bucket=bucket,
                Key=key,
                Body=source,
                ContentType=content_type,
                ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode("ascii"),
            )
        return {
            "bucket": bucket,
            "key": key,
            "versionId": require_version(response.get("VersionId")),
            "bytes": path.stat().st_size,
            "sha256": digest,
        }

    def upload_json(self, document: dict[str, Any], bucket: str, key: str) -> dict[str, Any]:
        payload = json.dumps(document, sort_keys=True, separators=(",", ":")).encode("utf-8")
        digest = hashlib.sha256(payload).hexdigest()
        response = self.client.put_object(
            Bucket=bucket,
            Key=key,
            Body=io.BytesIO(payload),
            ContentType="application/json",
            ChecksumSHA256=base64.b64encode(bytes.fromhex(digest)).decode("ascii"),
        )
        return {
            "bucket": bucket,
            "key": key,
            "versionId": require_version(response.get("VersionId")),
            "sha256": digest,
            "bytes": len(payload),
        }


def require_version(version: str | None) -> str:
    if not version or version == "null":
        raise WorkerError(Outcome.INCOMPATIBLE_RUNTIME, "S3 bucket versioning is required")
    return version


class GuardedReader(io.BufferedReader):
    """Check cancellation/deadline during checksum and SDK request body reads."""

    def __init__(self, path: Path, check: Callable[[], None]) -> None:
        super().__init__(io.FileIO(path, "rb"))
        self.check = check

    def read(self, size: int | None = -1) -> bytes:
        self.check()
        bounded = IO_CHUNK_BYTES if size is None or size < 0 else min(size, IO_CHUNK_BYTES)
        return super().read(bounded)


def noop_check() -> None:
    """Local fixture checksums have no cloud task deadline."""


def file_digest(path: Path, check: Callable[[], None] = noop_check) -> str:
    digest = hashlib.sha256()
    with GuardedReader(path, check) as source:
        while chunk := source.read(IO_CHUNK_BYTES):
            digest.update(chunk)
    return digest.hexdigest()
