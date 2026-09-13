"""Bound scratch use and safely unpack the deliberately narrow scene ZIP format."""

from __future__ import annotations

import shutil
import stat
import time
import zipfile
from collections.abc import Callable
from pathlib import Path, PurePosixPath

from workers.blender.models import Outcome, WorkerError
from workers.blender.streams import copy_stream

MAX_FILES = 20_000
MAX_PATH_DEPTH = 32
MAX_PATH_BYTES = 1024
MAX_COMPONENT_BYTES = 255
MAX_COMPRESSION_RATIO = 200
SAFETY_RESERVE_BYTES = 256 * 1024 * 1024


class ScratchBudget:
    def __init__(self, root: Path, limit: int) -> None:
        self.root = root
        self.limit = limit
        self.last_check = 0.0

    def check(self, *, force: bool = False) -> None:
        now = time.monotonic()
        if not force and now - self.last_check < 1:
            return
        self.last_check = now
        used = sum(path.stat().st_size for path in self.root.rglob("*") if path.is_file())
        if used >= self.limit or shutil.disk_usage(self.root).free < SAFETY_RESERVE_BYTES:
            raise WorkerError(
                Outcome.RESOURCE_EXHAUSTED, "Scratch budget or free-space reserve reached"
            )


def safe_relative(name: str) -> PurePosixPath:
    path = PurePosixPath(name)
    if (
        len(path.parts) > MAX_PATH_DEPTH
        or len(name.encode("utf-8")) > MAX_PATH_BYTES
        or any(len(part.encode("utf-8")) > MAX_COMPONENT_BYTES for part in path.parts)
    ):
        raise WorkerError(Outcome.INVALID_SCENE, "Source path exceeds nesting or length limits")
    if (
        not name
        or "\\" in name
        or ":" in name
        or "\x00" in name
        or path.is_absolute()
        or any(part in {"", ".", ".."} for part in name.split("/"))
    ):
        raise WorkerError(Outcome.INVALID_SCENE, "Unsafe path in source package")
    return path


def validate_entries(archive: zipfile.ZipFile, limit: int) -> list[zipfile.ZipInfo]:
    entries = archive.infolist()
    if len(entries) > MAX_FILES:
        raise WorkerError(Outcome.INVALID_SCENE, "ZIP contains too many entries")
    seen: set[str] = set()
    expanded = 0
    for entry in entries:
        name = entry.filename.rstrip("/") if entry.is_dir() else entry.filename
        path = safe_relative(name)
        mode = entry.external_attr >> 16
        if stat.S_ISLNK(mode) or (stat.S_IFMT(mode) not in {0, stat.S_IFDIR, stat.S_IFREG}):
            raise WorkerError(Outcome.INVALID_SCENE, "ZIP special files are unsupported")
        if str(path).casefold() in seen or entry.flag_bits & 1:
            raise WorkerError(Outcome.INVALID_SCENE, "ZIP contains duplicate or encrypted entries")
        seen.add(str(path).casefold())
        expanded += entry.file_size
        if (
            expanded > limit
            or entry.file_size > max(1, entry.compress_size) * MAX_COMPRESSION_RATIO
        ):
            raise WorkerError(Outcome.RESOURCE_EXHAUSTED, "ZIP expansion exceeds configured bounds")
        if entry.compress_type not in {zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED}:
            raise WorkerError(Outcome.INVALID_SCENE, "Unsupported ZIP compression method")
    return entries


def extract_entry(
    archive: zipfile.ZipFile,
    entry: zipfile.ZipInfo,
    target: Path,
    remaining: int,
    check: Callable[[], None],
) -> int:
    check()
    destination = target / entry.filename
    if entry.is_dir():
        destination.mkdir(parents=True, exist_ok=True)
        return 0
    destination.parent.mkdir(parents=True, exist_ok=True)
    with archive.open(entry) as reader, destination.open("xb") as writer:
        count, _digest = copy_stream(reader, writer, remaining, check)
    return count


def extract_zip(source: Path, target: Path, limit: int, check: Callable[[], None]) -> None:
    try:
        with zipfile.ZipFile(source) as archive:
            entries = validate_entries(archive, limit)
            total = 0
            for entry in entries:
                total += extract_entry(archive, entry, target, limit - total, check)
    except (zipfile.BadZipFile, FileExistsError, NotADirectoryError) as error:
        raise WorkerError(
            Outcome.INVALID_SCENE, "Invalid ZIP structure or file collision"
        ) from error


def prepare_scene(
    source: Path, root: Path, entry: str, limit: int, check: Callable[[], None]
) -> Path:
    scene = root / safe_relative(entry)
    if scene.suffix.lower() != ".blend":
        raise WorkerError(Outcome.INVALID_SCENE, "Selected scene must have a .blend extension")
    root.mkdir()
    if zipfile.is_zipfile(source):
        extract_zip(source, root, limit, check)
    else:
        if source.stat().st_size > limit:
            raise WorkerError(
                Outcome.RESOURCE_EXHAUSTED, "Packed scene exceeds expanded-source limit"
            )
        scene.parent.mkdir(parents=True, exist_ok=True)
        source.rename(scene)
    if not scene.is_file():
        raise WorkerError(Outcome.INVALID_SCENE, "Selected scene does not exist in package")
    # Blender itself validates compressed .blend files and their exact version.
    return scene
