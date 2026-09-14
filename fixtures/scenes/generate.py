"""Generate a tiny packed Cycles scene using the exact Blender release under test.

blender --background --factory-startup --disable-autoexec --python-exit-code 50 \
    --python fixtures/scenes/generate.py -- --output /tmp/sample.blend
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main() -> None:
    import bpy  # type: ignore[import-not-found]  # noqa: PLC0415 - Blender-only runtime.

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", required=True, type=Path)
    options = parser.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    bpy.ops.wm.read_factory_settings(use_empty=False)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    # Deliberately different from smoke overrides (320x180, 100%, 8 samples).
    scene.render.resolution_x = 96
    scene.render.resolution_y = 96
    scene.render.resolution_percentage = 50
    scene.render.image_settings.file_format = "PNG"
    scene.frame_start = 1
    scene.frame_end = 2
    cube = bpy.data.objects["Cube"]
    cube.rotation_euler[2] = 0.0
    cube.keyframe_insert(data_path="rotation_euler", frame=1)
    cube.rotation_euler[2] = 0.5
    cube.keyframe_insert(data_path="rotation_euler", frame=2)
    bpy.ops.file.pack_all()
    options.output.parent.mkdir(parents=True, exist_ok=True)
    # Runtime-owned asset paths must survive relocation into a worker's source root.
    bpy.ops.wm.save_as_mainfile(filepath=str(options.output.resolve()), relative_remap=False)
    print(f"Generated {options.output} with Blender {bpy.app.version_string}")


if __name__ == "__main__":
    main()
