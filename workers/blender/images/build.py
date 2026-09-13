"""Build an offline image from explicitly supplied and pinned release inputs."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
from pathlib import Path

REPOSITORY = Path(__file__).resolve().parents[3]


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-image", required=True)
    parser.add_argument("--oci-output", type=Path, help="Also export a local OCI image layout")
    parser.add_argument("--metadata-file", type=Path, help="Write BuildKit result digests")
    parser.add_argument("--blender-archive", required=True, type=Path)
    parser.add_argument("--blender-sha256", required=True)
    parser.add_argument("--blender-version", required=True)
    parser.add_argument("--wheelhouse", required=True, type=Path)
    parser.add_argument("--variant", required=True, choices=("cpu", "gpu"))
    parser.add_argument("--tag", required=True)
    return parser.parse_args()


def verify_inputs(options: argparse.Namespace) -> None:
    if not re.fullmatch(r"[^\s]+@sha256:[0-9a-f]{64}", options.base_image):
        raise ValueError("Base image must have an explicit SHA-256 digest")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", options.blender_version):
        raise ValueError("Blender version must be an exact release version")
    with options.blender_archive.open("rb") as archive:
        actual = hashlib.file_digest(archive, "sha256").hexdigest()
    if actual != options.blender_sha256:
        raise ValueError("Blender archive does not match the supplied upstream SHA-256")
    if not options.wheelhouse.is_dir():
        raise ValueError("An offline wheelhouse matching requirements.lock is required")


def copy_context(context: Path, options: argparse.Namespace) -> None:
    for relative in ("workers/blender", "workers/contracts", "packages/contracts/schemas"):
        shutil.copytree(
            REPOSITORY / relative,
            context / relative,
            ignore=shutil.ignore_patterns("__pycache__", "tests", "*.pyc"),
        )
    inputs = context / "image-inputs"
    inputs.mkdir()
    shutil.copyfile(options.blender_archive, inputs / "blender.tar.xz")
    shutil.copytree(options.wheelhouse, inputs / "wheels")


def main() -> None:
    options = parse_arguments()
    verify_inputs(options)
    with tempfile.TemporaryDirectory(prefix="blendfarm-image-") as directory:
        context = Path(directory)
        copy_context(context, options)
        command = [
            "docker",
            "buildx",
            "build",
            "--output",
            "type=docker",
            "--platform",
            "linux/amd64",
            "--network",
            "none",
            "--file",
            str(context / "workers/blender/images/Dockerfile"),
            "--target",
            options.variant,
            "--tag",
            options.tag,
        ]
        if options.metadata_file is not None:
            command.extend(["--metadata-file", str(options.metadata_file.resolve())])
        base_image = options.base_image
        if base_image.startswith("oci-layout://"):
            command.extend(["--build-context", f"runtime-base={base_image}"])
            base_image = "runtime-base"
        if options.oci_output is not None:
            # Keep OCI last: BuildKit uses the last exporter's descriptor in index/metadata.
            command.extend(["--output", f"type=oci,dest={options.oci_output.resolve()},tar=false"])
        for key, value in {
            "BASE_IMAGE": base_image,
            "BLENDER_VERSION": options.blender_version,
            "BLENDER_SHA256": options.blender_sha256,
            "WORKER_VARIANT": options.variant,
        }.items():
            command.extend(["--build-arg", f"{key}={value}"])
        subprocess.run([*command, str(context)], check=True)  # noqa: S603 - explicit argument list.
    print(
        json.dumps(
            {
                "status": "BUILT_NOT_CERTIFIED",
                "tag": options.tag,
                "baseImage": options.base_image,
                "blenderVersion": options.blender_version,
                "blenderArchiveSha256": options.blender_sha256,
                "variant": options.variant,
                "releaseEvidence": None,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
