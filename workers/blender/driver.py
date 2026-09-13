"""Trusted Blender-side adapter. Invoke only with the pinned Blender interpreter.

The wrapper uses an inherited event pipe and explicit stdin frame permissions.
Blender stdout is diagnostic text, never a frame-completion protocol.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path
from typing import Any, TextIO

# Blender's embedded Python is separate from the wrapper venv. This trusted path
# imports only stdlib-based driver helpers, never uploaded scene modules.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from workers.blender.devices import DeviceUnavailableError, select_device


class SceneUnsupportedError(ValueError):
    """An uploaded scene needs an output or dependency contract we do not support."""


def configure_device(bpy: Any, policy: str) -> dict[str, object]:
    if policy == "CPU":
        return select_device(policy)
    preferences = bpy.context.preferences.addons["cycles"].preferences
    return select_device(policy, preferences)


def apply_settings(scene: Any, request: dict[str, Any], backend: str) -> None:
    settings = request["render"]
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = settings["resolutionX"]
    scene.render.resolution_y = settings["resolutionY"]
    scene.render.resolution_percentage = settings["resolutionPercentage"]
    scene.cycles.samples = settings["samples"]
    scene.cycles.device = "CPU" if backend == "CPU" else "GPU"
    scene.render.image_settings.file_format = settings["format"]
    scene.render.use_file_extension = True
    scene.render.use_border = False
    scene.render.use_crop_to_border = False
    scene.render.use_stamp = False


def check_output_nodes(node_tree: Any, visited: set[int]) -> None:
    if node_tree is None or id(node_tree) in visited:
        return
    visited.add(id(node_tree))
    for node in node_tree.nodes:
        if node.bl_idname == "CompositorNodeOutputFile":
            raise SceneUnsupportedError("Compositor File Output nodes are unsupported")
        if node.type == "GROUP":
            check_output_nodes(node.node_tree, visited)


def validate_scene(bpy: Any, scene: Any, source_root: Path) -> None:
    if scene.render.use_multiview:
        raise SceneUnsupportedError("Multiview output is unsupported")
    if scene.camera is None:
        raise SceneUnsupportedError("Selected scene has no camera")
    check_output_nodes(scene.node_tree, set())
    allowed_roots = [source_root]
    if datafiles := bpy.utils.system_resource("DATAFILES"):
        # Factory scenes reference assets shipped in the immutable Blender runtime.
        allowed_roots.append(Path(datafiles).resolve())
    for dependency in bpy.utils.blend_paths(absolute=True, packed=False):
        path = Path(dependency).resolve()
        if not path.exists() or not any(path.is_relative_to(root) for root in allowed_roots):
            raise SceneUnsupportedError("Scene has missing or out-of-package external dependencies")


def send_event(channel: TextIO, event: dict[str, Any]) -> None:
    channel.write(json.dumps(event, separators=(",", ":")) + "\n")
    channel.flush()


def render_commands(bpy: Any, scene: Any, config: dict[str, Any], channel: TextIO) -> None:
    request = config["request"]
    output = Path(config["outputRoot"])
    for line in sys.stdin:
        command = json.loads(line)
        if command.get("action") == "STOP":
            return
        frame = command.get("frame")
        if command.get("action") != "RENDER" or frame not in request["frames"]:
            raise SceneUnsupportedError("Wrapper supplied an unexpected frame command")
        scene.frame_set(frame)
        # Frame evaluation may restore keyed render values from the uploaded scene.
        apply_settings(scene, request, config["actualBackend"])
        target = output / f"frame-{frame}.png"
        scene.render.filepath = str(target)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True, scene=scene.name)
        send_event(
            channel,
            {"event": "FRAME_READY", "frame": frame, "renderSeconds": time.monotonic() - started},
        )


def run_driver(bpy: Any, config: dict[str, Any], channel: TextIO) -> None:
    request = config["request"]
    if bpy.app.version != tuple(int(part) for part in request["blenderVersion"].split(".")):
        raise DeviceUnavailableError("Blender version does not match immutable request")
    if config.get("probe"):
        actual = configure_device(bpy, request["devicePolicy"])
        send_event(channel, {"event": "RUNTIME_READY", "actualDevice": actual})
        return
    bpy.ops.wm.open_mainfile(filepath=config["scenePath"], load_ui=False, use_scripts=False)
    scene_name = request.get("sceneName")
    scene = bpy.data.scenes.get(scene_name) if scene_name else bpy.context.scene
    if scene is None:
        raise SceneUnsupportedError("Selected scene name does not exist")
    validate_scene(bpy, scene, Path(config["sourceRoot"]).resolve())
    actual = configure_device(bpy, request["devicePolicy"])
    apply_settings(scene, request, str(actual["backend"]))
    config["actualBackend"] = actual["backend"]
    send_event(channel, {"event": "RUNTIME_READY", "actualDevice": actual})
    render_commands(bpy, scene, config, channel)


def main() -> None:
    import bpy  # type: ignore[import-not-found]  # noqa: PLC0415 - Blender runtime only.

    parser = argparse.ArgumentParser()
    parser.add_argument("--config", required=True, type=Path)
    parser.add_argument("--event-fd", required=True, type=int)
    arguments = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    config = json.loads(arguments.config.read_text(encoding="utf-8"))
    with os.fdopen(arguments.event_fd, "w", encoding="utf-8") as channel:
        try:
            run_driver(bpy, config, channel)
        except DeviceUnavailableError as error:
            send_event(
                channel, {"event": "ERROR", "code": "INCOMPATIBLE_RUNTIME", "message": str(error)}
            )
            raise
        except SceneUnsupportedError as error:
            send_event(channel, {"event": "ERROR", "code": "INVALID_SCENE", "message": str(error)})
            raise


if __name__ == "__main__":
    main()
