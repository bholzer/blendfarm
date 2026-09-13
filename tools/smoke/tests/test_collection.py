"""Independent evidence verification catches corrupt pixels and wrong provider identity."""

import struct
import zlib
from io import BytesIO
from unittest.mock import Mock

import pytest
from PIL import Image

from tools.smoke.collect import provider_evidence, validate_png


def test_header_only_file_is_not_a_verified_frame() -> None:
    content = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8 + struct.pack(">II", 320, 180)
    with pytest.raises((OSError, SyntaxError)):
        validate_png(content)


def png_chunk(kind: bytes, data: bytes) -> bytes:
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def test_bad_compressed_pixels_with_valid_chunk_checksums_are_rejected() -> None:
    header = png_chunk(b"IHDR", struct.pack(">IIBBBBB", 320, 180, 8, 2, 0, 0, 0))
    content = (
        b"\x89PNG\r\n\x1a\n" + header + png_chunk(b"IDAT", b"not-zlib") + png_chunk(b"IEND", b"")
    )
    with pytest.raises(OSError):
        validate_png(content)


def test_complete_png_decodes_at_the_requested_size() -> None:
    output = BytesIO()
    Image.new("RGB", (320, 180), color="red").save(output, format="PNG")
    validate_png(output.getvalue())


def test_provider_image_must_equal_the_pinned_candidate() -> None:
    request = {
        "jobName": "smoke",
        "jobQueue": "queue",
        "jobDefinition": "definition:7",
        "parameters": {"manifestSha256": "abc"},
        "tags": {"request": "abc"},
    }
    batch = Mock()
    batch.describe_jobs.return_value = {
        "jobs": [
            {
                **request,
                "jobId": "physical",
                "status": "SUCCEEDED",
                "container": {"image": "wrong"},
            }
        ]
    }
    state = {
        "jobId": "physical",
        "profile": "cpu",
        "submission": request,
        "stack": {"CpuImageUri": "pinned@sha256:abc"},
    }
    with pytest.raises(ValueError, match="pinned candidate"):
        provider_evidence(batch, state)
