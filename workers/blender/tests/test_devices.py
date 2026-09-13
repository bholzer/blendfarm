from __future__ import annotations

import io
import json
from dataclasses import dataclass
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from workers.blender.devices import Device, DeviceUnavailableError, select_device
from workers.blender.driver import (
    SceneUnsupportedError,
    apply_settings,
    configure_device,
    run_driver,
    validate_scene,
)


@dataclass
class FakeDevice:
    name: str
    type: str
    use: bool = True


class Preferences:
    def __init__(self, available: dict[str, list[Device]]) -> None:
        self.available = available
        self.compute_device_type = "NONE"
        self.devices: list[Device] = []
        self.probes: list[str] = []

    def refresh_devices(self) -> None:
        self.probes.append(self.compute_device_type)
        self.devices = self.available.get(self.compute_device_type, [])


def test_cpu_does_not_access_gpu_preferences() -> None:
    assert configure_device(SimpleNamespace(), "CPU") == {"backend": "CPU", "devices": ["CPU"]}


def test_runtime_probe_accepts_exact_numeric_lts_release() -> None:
    bpy = SimpleNamespace(app=SimpleNamespace(version=(4, 5, 13), version_string="4.5.13 LTS"))
    channel = io.StringIO()
    config = {"request": {"blenderVersion": "4.5.13", "devicePolicy": "CPU"}, "probe": True}

    run_driver(bpy, config, channel)

    assert json.loads(channel.getvalue()) == {
        "event": "RUNTIME_READY",
        "actualDevice": {"backend": "CPU", "devices": ["CPU"]},
    }


def test_runtime_probe_rejects_different_numeric_release() -> None:
    bpy = SimpleNamespace(app=SimpleNamespace(version=(4, 5, 12), version_string="4.5.12 LTS"))
    channel = io.StringIO()
    config = {"request": {"blenderVersion": "4.5.13", "devicePolicy": "CPU"}, "probe": True}

    with pytest.raises(DeviceUnavailableError):
        run_driver(bpy, config, channel)

    assert channel.getvalue() == ""


def test_bundled_dependency_symlink_cannot_escape_runtime(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    datafiles = tmp_path / "runtime-data"
    datafiles.mkdir()
    outside = tmp_path / "outside.blend"
    outside.write_bytes(b"not a packaged dependency")
    link = datafiles / "brush.blend"
    link.symlink_to(outside)
    bpy = SimpleNamespace(
        utils=SimpleNamespace(
            system_resource=lambda _: str(datafiles),
            blend_paths=lambda **_: [str(link)],
        )
    )
    scene = SimpleNamespace(
        render=SimpleNamespace(use_multiview=False), camera=object(), node_tree=None
    )

    with pytest.raises(SceneUnsupportedError):
        validate_scene(bpy, scene, source)


def test_gpu_disables_cpu_and_nonselected_backends() -> None:
    devices: list[Device] = [FakeDevice("NVIDIA", "OPTIX"), FakeDevice("CPU", "CPU")]
    preferences = Preferences({"OPTIX": devices})
    assert select_device("OPTIX", preferences) == {"backend": "OPTIX", "devices": ["NVIDIA"]}
    assert [device.use for device in devices] == [True, False]


def test_cuda_fallback_requires_explicit_policy() -> None:
    preferences = Preferences({"CUDA": [FakeDevice("NVIDIA", "CUDA")]})
    with pytest.raises(DeviceUnavailableError):
        select_device("OPTIX", preferences)
    assert preferences.probes == ["OPTIX"]
    assert select_device("OPTIX_WITH_CUDA_FALLBACK", preferences)["backend"] == "CUDA"


def test_gpu_never_falls_back_to_cpu() -> None:
    preferences = Preferences({"OPTIX": [FakeDevice("CPU", "CPU")]})
    with pytest.raises(DeviceUnavailableError, match="CPU fallback is prohibited"):
        select_device("OPTIX_WITH_CUDA_FALLBACK", preferences)


def test_saved_scene_settings_do_not_overwrite_explicit_override(document: dict[str, Any]) -> None:
    scene = SimpleNamespace(
        render=SimpleNamespace(
            resolution_x=96,
            resolution_y=96,
            resolution_percentage=50,
            image_settings=SimpleNamespace(),
        ),
        cycles=SimpleNamespace(samples=4),
    )
    apply_settings(scene, document, "CPU")
    assert (scene.render.resolution_x, scene.render.resolution_y) == (320, 180)
    assert scene.render.resolution_percentage == 100
    assert scene.cycles.samples == document["render"]["samples"]
    assert scene.cycles.device == "CPU"


def test_frame_evaluation_cannot_restore_cpu_or_old_settings(
    document: dict[str, Any], monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from unittest.mock import MagicMock  # noqa: PLC0415 - driver channel fixture.

    from workers.blender.driver import render_commands  # noqa: PLC0415 - narrow driver test.

    scene = SimpleNamespace(
        render=SimpleNamespace(image_settings=SimpleNamespace()),
        cycles=SimpleNamespace(),
        name="Scene",
    )

    def frame_set(_frame: int) -> None:
        scene.cycles.device = "CPU"
        scene.cycles.samples = 999

    scene.frame_set = frame_set
    render = MagicMock()
    bpy = SimpleNamespace(ops=SimpleNamespace(render=SimpleNamespace(render=render)))
    monkeypatch.setattr("sys.stdin", io.StringIO('{"action":"RENDER","frame":1}\n'))
    render_commands(
        bpy,
        scene,
        {"request": document, "outputRoot": str(tmp_path), "actualBackend": "OPTIX"},
        io.StringIO(),
    )
    render.assert_called_once_with(write_still=True, scene="Scene")
    assert scene.cycles.device == "GPU"
    assert scene.cycles.samples == document["render"]["samples"]
    assert scene.render.resolution_x == 320
