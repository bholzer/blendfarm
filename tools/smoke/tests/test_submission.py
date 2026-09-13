"""Failure cases that can otherwise duplicate paid work or lose stop intent."""

from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest

from tools.smoke.common import read_json
from tools.smoke.run import reconcile, stop_job, submit_once


def prepared() -> dict[str, Any]:
    return {
        "status": "PREPARED",
        "submission": {
            "jobName": "smoke_unique",
            "jobQueue": "queue-arn",
            "jobDefinition": "definition:7",
            "parameters": {"manifestSha256": "abc"},
            "tags": {"blendfarm:request-sha256": "abc"},
        },
    }


def test_unknown_submission_is_persisted_and_never_blindly_retried(tmp_path: Path) -> None:
    batch = Mock()
    batch.submit_job.side_effect = TimeoutError("Response lost after acceptance")
    state = prepared()
    path = tmp_path / "state.json"
    with pytest.raises(TimeoutError):
        submit_once(batch, state, path)
    assert read_json(path)["status"] == "SUBMISSION_UNKNOWN"
    batch.get_paginator.return_value.paginate.return_value = [{"jobSummaryList": []}]
    with pytest.raises(RuntimeError, match="Do not resubmit"):
        submit_once(batch, read_json(path), path)
    batch.submit_job.assert_called_once()


def test_same_name_with_wrong_revision_is_not_adopted() -> None:
    batch = Mock()
    state = prepared()
    batch.get_paginator.return_value.paginate.return_value = [
        {
            "jobSummaryList": [{"jobName": "smoke_unique", "jobId": "physical-job"}],
        }
    ]
    batch.describe_jobs.return_value = {
        "jobs": [{**state["submission"], "jobDefinition": "definition:8"}]
    }
    with pytest.raises(RuntimeError, match="jobDefinition"):
        reconcile(batch, state)


def test_stop_intent_survives_failed_cancel_api(tmp_path: Path) -> None:
    batch = Mock()
    batch.cancel_job.side_effect = TimeoutError("Network unavailable")
    state = {**prepared(), "status": "SUBMITTED", "jobId": "physical-job"}
    path = tmp_path / "state.json"
    with pytest.raises(TimeoutError):
        stop_job(batch, state, path)
    assert read_json(path)["status"] == "STOPPING"
    batch.terminate_job.assert_not_called()


def test_queued_to_running_cancel_race_is_terminated(tmp_path: Path) -> None:
    batch = Mock()
    batch.describe_jobs.side_effect = [
        {"jobs": [{"status": "RUNNING"}]},
        {"jobs": [{"status": "FAILED"}]},
    ]
    state = {**prepared(), "jobId": "physical-job"}
    assert stop_job(batch, state, tmp_path / "state.json")["status"] == "FAILED"
    batch.cancel_job.assert_called_once()
    batch.terminate_job.assert_called_once()
