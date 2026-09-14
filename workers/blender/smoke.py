"""Run a real local Blender fixture without AWS; this does not certify M01 networking."""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path
from tempfile import TemporaryDirectory

from workers.blender.models import Outcome, WorkerError
from workers.blender.rendering import BlenderSession, validate_png
from workers.blender.scratch import prepare_scene
from workers.blender.storage import file_digest

REPOSITORY = Path(__file__).resolve().parents[2]


def arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--blender-bin", required=True)
    parser.add_argument("--blender-version", required=True)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument(
        "--device-policy", default="CPU", choices=("CPU", "OPTIX", "OPTIX_WITH_CUDA_FALLBACK")
    )
    return parser.parse_args()


def main() -> None:
    options = arguments()
    options.output.mkdir(parents=True, exist_ok=True)
    root = options.output.resolve()
    scene = root / "sample.blend"
    subprocess.run(  # noqa: S603 - trusted generator and argument array.
        [
            options.blender_bin,
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "50",
            "--python",
            str(REPOSITORY / "fixtures/scenes/generate.py"),
            "--",
            "--output",
            str(scene),
        ],
        check=True,
        timeout=120,
    )
    request = json.loads(
        (REPOSITORY / "packages/contracts/fixtures/render-task-request.valid.json").read_text()
    )
    request.update(
        blenderVersion=options.blender_version, devicePolicy=options.device_policy, frames=[1]
    )
    request["render"].update(
        resolutionX=320, resolutionY=180, resolutionPercentage=100, samples=8, format="PNG"
    )
    deadline = time.monotonic() + 120

    def check() -> None:
        if time.monotonic() > deadline:
            raise WorkerError(Outcome.RESOURCE_EXHAUSTED, "Local smoke deadline exceeded")

    with TemporaryDirectory(prefix="worker-", dir=root) as directory:
        download = Path(directory) / "download.blend"
        shutil.copyfile(scene, download)
        source_root = Path(directory) / "source"
        scene = prepare_scene(download, source_root, "sample.blend", 10 * 1024 * 1024, check)
        config = root / "driver-config.json"
        config.write_text(
            json.dumps(
                {
                    "request": request,
                    "scenePath": str(scene),
                    "sourceRoot": str(source_root),
                    "outputRoot": str(root),
                }
            )
        )

        session = BlenderSession(options.blender_bin, config, check)
        try:
            ready = session.event()
            frame = session.render(1)
            validate_png(root / "frame-1.png", (320, 180))
            session.finish()
        finally:
            session.close()
    report = {
        "scope": "LOCAL_BLENDER_ONLY",
        "runtime": ready,
        "frame": frame,
        "width": 320,
        "height": 180,
        "sha256": file_digest(root / "frame-1.png"),
    }
    (root / "local-smoke.json").write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
