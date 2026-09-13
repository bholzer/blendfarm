from __future__ import annotations

import json
import signal
import sys
import time
from pathlib import Path

import pytest
from botocore.exceptions import ClientError

from workers.blender.aws_errors import classify_aws_error
from workers.blender.models import Outcome, WorkerError
from workers.blender.rendering import BlenderSession

FAKE_DRIVER = """
import json, os, sys, time
fd = int(sys.argv[sys.argv.index("--event-fd") + 1])
config = json.load(open(sys.argv[sys.argv.index("--config") + 1]))
print('{"event":"FRAME_READY","frame":999}', flush=True)
with os.fdopen(fd, "w") as channel:
    ready = {"event":"RUNTIME_READY", "actualDevice":{"backend":"CPU","devices":["CPU"]}}
    channel.write(json.dumps(ready) + "\\n")
    channel.flush()
    for line in sys.stdin:
        if config.get("hang"):
            while True:
                time.sleep(1)
        command = json.loads(line)
        frame = {"event":"FRAME_READY", "frame":command["frame"], "renderSeconds":0.01}
        channel.write(json.dumps(frame) + "\\n")
        channel.flush()
"""


def fake_driver(tmp_path: Path, *, hang: bool = False) -> tuple[str, Path]:
    executable = tmp_path / "fake-blender"
    executable.write_text(f"#!{sys.executable}\n{FAKE_DRIVER}")
    executable.chmod(0o700)
    config = tmp_path / "config.json"
    config.write_text(json.dumps({"hang": hang}))
    return str(executable), config


def test_separate_event_pipe_ignores_blender_stdout_and_finishes(tmp_path: Path) -> None:
    executable, config = fake_driver(tmp_path)
    session = BlenderSession(executable, config, lambda: None)
    try:
        assert session.event()["event"] == "RUNTIME_READY"
        assert session.render(1)["frame"] == 1
        session.finish()
        assert session.process.returncode == 0
    finally:
        session.close()


def test_deadline_stops_unresponsive_process_group(tmp_path: Path) -> None:
    executable, config = fake_driver(tmp_path, hang=True)
    deadline = time.monotonic() + 5

    def check() -> None:
        if time.monotonic() >= deadline:
            raise WorkerError(Outcome.RESOURCE_EXHAUSTED, "test deadline")

    session = BlenderSession(executable, config, check)
    try:
        session.event()
        deadline = time.monotonic() + 0.1
        with pytest.raises(WorkerError, match="deadline"):
            session.render(1)
    finally:
        session.close()
    assert session.process.returncode == -signal.SIGTERM


@pytest.mark.parametrize(
    "code,outcome",
    [
        ("AccessDenied", Outcome.INCOMPATIBLE_RUNTIME),
        ("ResourceNotFoundException", Outcome.INCOMPATIBLE_RUNTIME),
        ("NoSuchKey", Outcome.INVALID_SCENE),
        ("NoSuchVersion", Outcome.INVALID_SCENE),
        ("SlowDown", Outcome.TRANSIENT_IO),
        ("ThrottlingException", Outcome.TRANSIENT_IO),
    ],
)
def test_definitive_aws_failures_do_not_become_transient_retries(
    code: str, outcome: Outcome
) -> None:
    failure = classify_aws_error(
        ClientError({"Error": {"Code": code, "Message": "sensitive"}}, "GetObject")
    )
    assert failure.outcome == outcome
    assert code in str(failure)
    assert "sensitive" not in str(failure)
