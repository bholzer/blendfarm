from __future__ import annotations

import json
import zipfile
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from PIL import Image

from workers.blender.coordination import ClaimIdentity, Coordination
from workers.blender.models import TaskRequest, WorkerError
from workers.blender.rendering import blender_command, validate_png
from workers.blender.scratch import prepare_scene, safe_relative
from workers.blender.storage import Storage
from workers.blender.worker import RuntimeGuard, Worker, WorkerPaths


@pytest.mark.parametrize(
    "name",
    [
        "../scene.blend",
        "/scene.blend",
        "C:/scene.blend",
        "a\\b.blend",
        "a/../scene.blend",
        "a//scene.blend",
        "./scene.blend",
    ],
)
def test_unsafe_archive_paths_are_rejected(name: str) -> None:
    with pytest.raises(WorkerError):
        safe_relative(name)


def test_zip_symlink_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w") as archive:
        entry = zipfile.ZipInfo("scene.blend")
        entry.create_system = 3
        entry.external_attr = 0o120777 << 16
        archive.writestr(entry, "/etc/passwd")
    with pytest.raises(WorkerError, match="special files"):
        prepare_scene(source, tmp_path / "scene", "scene.blend", 1024, lambda: None)


def test_zip_expansion_budget_is_enforced(tmp_path: Path) -> None:
    source = tmp_path / "source.zip"
    with zipfile.ZipFile(source, "w") as archive:
        archive.writestr("scene.blend", b"x" * 2048)
    with pytest.raises(WorkerError, match="expansion"):
        prepare_scene(source, tmp_path / "scene", "scene.blend", 1024, lambda: None)


def test_selected_packed_scene_is_preserved(tmp_path: Path) -> None:
    source = tmp_path / "download"
    source.write_bytes(b"BLENDER-test-source")
    scene = prepare_scene(source, tmp_path / "scene", "nested/main.blend", 1024, lambda: None)
    assert scene.read_bytes() == b"BLENDER-test-source"
    assert not source.exists()


def test_png_dimensions_and_integrity_are_checked(tmp_path: Path) -> None:
    image = tmp_path / "image.png"
    Image.new("RGB", (320, 180)).save(image)
    validate_png(image, (320, 180))
    with pytest.raises(WorkerError, match="dimensions"):
        validate_png(image, (96, 96))
    image.write_bytes(image.read_bytes()[:-12])
    with pytest.raises(WorkerError, match="integrity"):
        validate_png(image, (320, 180))


def test_blender_cli_has_safe_ordered_arguments(tmp_path: Path) -> None:
    config = tmp_path / "scene ; arbitrary.json"
    command = blender_command("/opt/blender/blender", config, 42)
    assert command.index("--disable-autoexec") < command.index("--python")
    assert command[command.index("--python-exit-code") + 1] == "50"
    assert command[command.index("--config") + 1] == str(config)
    assert "--" in command


def test_artifact_uploaded_before_validated_manifest(
    task_request: TaskRequest, tmp_path: Path
) -> None:
    storage = MagicMock(spec=Storage)
    coordination = MagicMock(spec=Coordination)
    coordination.identity = ClaimIdentity("table", "job-a", "execution-a")
    worker = Worker(task_request, storage, coordination, WorkerPaths(tmp_path, "/blender"))
    worker.actual_device = {"backend": "CPU", "devices": ["CPU"]}
    worker.guard = MagicMock(spec=RuntimeGuard)
    image = tmp_path / "frame-1.png"
    Image.new("RGB", (320, 180)).save(image)
    storage.upload_file.return_value = {
        "bucket": task_request.source.bucket,
        "key": f"{worker.prefix}/frames/000001/image.png",
        "versionId": "artifact-version",
        "bytes": image.stat().st_size,
        "sha256": "a" * 64,
    }
    storage.upload_json.return_value = {
        "bucket": task_request.source.bucket,
        "key": f"{worker.prefix}/manifests/frame-1.json",
        "versionId": "manifest-version",
        "sha256": "b" * 64,
        "bytes": 800,
    }
    worker._publish_frame(1, image, 0.5)
    assert [call[0] for call in storage.mock_calls] == ["upload_file", "upload_json"]
    manifest = storage.upload_json.call_args.args[0]
    assert manifest["artifacts"][0]["versionId"] == "artifact-version"
    assert manifest["artifacts"][0]["width"] == 320
    assert worker.frame_manifests[0]["versionId"] == "manifest-version"


def test_normalized_dimensions_apply_percentage(document: dict[str, Any]) -> None:
    document["render"].update(resolutionX=321, resolutionY=181, resolutionPercentage=50)
    task_request = TaskRequest.from_bytes(json.dumps(document).encode())
    assert task_request.render.dimensions == (160, 90)


def test_crc_valid_but_undecodable_png_is_rejected(tmp_path: Path) -> None:
    import struct  # noqa: PLC0415 - specialized corruption fixture.
    import zlib  # noqa: PLC0415 - specialized corruption fixture.

    image = tmp_path / "bad-idat.png"
    Image.new("RGB", (2, 2)).save(image)
    original = image.read_bytes()
    chunks = bytearray(original[:8])
    offset = 8
    while offset < len(original):
        size = struct.unpack(">I", original[offset : offset + 4])[0]
        kind = original[offset + 4 : offset + 8]
        data = original[offset + 8 : offset + 8 + size]
        if kind == b"IDAT":
            data = b"not-zlib-data"
        chunks.extend(struct.pack(">I", len(data)) + kind + data)
        chunks.extend(struct.pack(">I", zlib.crc32(kind + data)))
        offset += size + 12
    image.write_bytes(chunks)
    with pytest.raises(WorkerError, match="integrity"):
        validate_png(image, (2, 2))


@pytest.mark.parametrize("name", ["/".join(["a"] * 33) + "/scene.blend", "a" * 256 + ".blend"])
def test_path_depth_and_component_limits_precede_filesystem_use(name: str) -> None:
    with pytest.raises(WorkerError, match="nesting or length"):
        safe_relative(name)


def test_integral_json_numbers_have_identical_worker_identity(document: dict[str, Any]) -> None:
    document["attempt"] = 1.0
    document["frames"] = [1.0]
    document["render"]["resolutionX"] = 320.0
    document["limits"]["runtimeSeconds"] = 60.0
    task_request = TaskRequest.from_bytes(json.dumps(document).encode())
    assert task_request.coordination_key["SK"].endswith("#1")
    assert f"{task_request.frames[0]:06d}" == "000001"
    assert type(task_request.render.resolution_x) is int
    assert type(task_request.document["render"]["resolutionX"]) is int
    assert type(task_request.limits.runtime_seconds) is int


def test_summary_access_denied_is_not_a_transient_retry(
    task_request: TaskRequest, tmp_path: Path
) -> None:
    from botocore.exceptions import ClientError  # noqa: PLC0415 - focused AWS boundary fixture.

    from workers.blender.models import Outcome  # noqa: PLC0415 - outcome assertion.

    storage = MagicMock(spec=Storage)
    coordination = MagicMock(spec=Coordination)
    coordination.identity = ClaimIdentity("table", "job-a", "execution-a")
    worker = Worker(task_request, storage, coordination, WorkerPaths(tmp_path, "/blender"))
    worker.frame_manifests = [
        {
            "bucket": task_request.source.bucket,
            "key": f"{worker.prefix}/manifests/frame-1.json",
            "versionId": "v1",
            "sha256": "a" * 64,
        }
    ]
    storage.upload_json.side_effect = ClientError({"Error": {"Code": "AccessDenied"}}, "PutObject")
    assert worker._publish_summary(Outcome.SUCCESS, None) == Outcome.INCOMPATIBLE_RUNTIME
    storage.upload_json.assert_called_once()
