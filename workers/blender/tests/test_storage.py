from __future__ import annotations

import hashlib
import io
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from botocore.response import StreamingBody
from botocore.stub import Stubber

from workers.blender.models import ObjectRef, Outcome, WorkerError
from workers.blender.storage import Storage, require_version

if TYPE_CHECKING:
    from types_boto3_s3 import S3Client


def test_source_read_uses_exact_version_and_checks_whole_file(s3: S3Client, tmp_path: Path) -> None:
    payload = b"packed source bytes"
    reference = ObjectRef(
        "data-bucket", "inputs/scene.blend", "immutable-v7", hashlib.sha256(payload).hexdigest()
    )
    raw = io.BytesIO(payload)
    body = StreamingBody(raw, len(payload))
    with Stubber(s3) as stubber:
        stubber.add_response(
            "get_object",
            {
                "VersionId": "immutable-v7",
                "ContentLength": len(payload),
                "Body": body,
                "ETag": '"not-the-whole-file-checksum-7"',
            },
            {"Bucket": "data-bucket", "Key": "inputs/scene.blend", "VersionId": "immutable-v7"},
        )
        Storage(s3).download(reference, tmp_path / "scene", 1024, lambda: None)
        stubber.assert_no_pending_responses()
    assert (tmp_path / "scene").read_bytes() == payload
    assert raw.closed


@pytest.mark.parametrize("bad_version,bad_digest", [(True, False), (False, True)])
def test_source_identity_mismatch_fails(
    s3: S3Client, tmp_path: Path, bad_version: bool, bad_digest: bool
) -> None:
    payload = b"source"
    digest = "0" * 64 if bad_digest else hashlib.sha256(payload).hexdigest()
    reference = ObjectRef("data-bucket", "scene", "v1", digest)
    with Stubber(s3) as stubber:
        stubber.add_response(
            "get_object",
            {
                "VersionId": "v2" if bad_version else "v1",
                "ContentLength": len(payload),
                "Body": StreamingBody(io.BytesIO(payload), len(payload)),
            },
        )
        with pytest.raises(WorkerError):
            Storage(s3).download(reference, tmp_path / "scene", 1024, lambda: None)


def test_oversized_source_rejected_before_local_write(s3: S3Client, tmp_path: Path) -> None:
    with Stubber(s3) as stubber:
        stubber.add_response(
            "get_object",
            {
                "VersionId": "v1",
                "ContentLength": 2048,
                "Body": StreamingBody(io.BytesIO(b""), 2048),
            },
        )
        with pytest.raises(WorkerError) as failure:
            Storage(s3).download(
                ObjectRef("data-bucket", "scene", "v1", "0" * 64),
                tmp_path / "scene",
                1024,
                lambda: None,
            )
    assert failure.value.outcome == Outcome.RESOURCE_EXHAUSTED
    assert not (tmp_path / "scene").exists()


@pytest.mark.parametrize("version", [None, "", "null"])
def test_versionless_publication_is_rejected(version: str | None) -> None:
    with pytest.raises(WorkerError, match="versioning"):
        require_version(version)


def test_checksum_pass_honors_cancellation_between_chunks(tmp_path: Path) -> None:
    from workers.blender.storage import file_digest  # noqa: PLC0415 - focused guard regression.

    path = tmp_path / "large-image"
    path.write_bytes(b"a" * (2 * 1024 * 1024))
    checks = 0

    def check() -> None:
        nonlocal checks
        checks += 1
        if checks > 1:
            raise WorkerError(Outcome.CANCELLED, "cancelled during checksum")

    with pytest.raises(WorkerError, match="during checksum"):
        file_digest(path, check)


def test_upload_body_honors_cancellation_between_chunks(tmp_path: Path) -> None:
    from workers.blender.storage import GuardedReader  # noqa: PLC0415 - focused guard regression.

    path = tmp_path / "large-image"
    path.write_bytes(b"a" * (2 * 1024 * 1024))
    cancelled = False

    def check() -> None:
        if cancelled:
            raise WorkerError(Outcome.CANCELLED, "cancelled during upload")

    with GuardedReader(path, check) as reader:
        assert len(reader.read()) == 1024 * 1024
        cancelled = True
        with pytest.raises(WorkerError, match="during upload"):
            reader.read()
