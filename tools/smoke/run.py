"""Submit once, retain ambiguity, and bound waiting/termination."""

import time
from pathlib import Path
from typing import Any

from .common import TERMINAL, WAIT_SECONDS, client, read_json, save_json

POLL_SECONDS = 15
STOP_WAIT_SECONDS = 300


def poll(batch: Any, job_id: str, seconds: int) -> dict[str, Any]:
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        jobs = batch.describe_jobs(jobs=[job_id])["jobs"]
        if not jobs:
            raise RuntimeError(
                "Submitted job is absent; retain state and reconcile before retrying"
            )
        job = jobs[0]
        if job["status"] in TERMINAL:
            return dict(job)
        time.sleep(POLL_SECONDS)
    raise TimeoutError("Bounded smoke wait expired")


def reconcile(batch: Any, state: dict[str, Any]) -> str:
    request = state["submission"]
    pages = batch.get_paginator("list_jobs").paginate(
        jobQueue=request["jobQueue"],
        filters=[{"name": "JOB_NAME", "values": [request["jobName"]]}],
        PaginationConfig={"MaxItems": 100},
    )
    matches = [
        job
        for page in pages
        for job in page["jobSummaryList"]
        if job["jobName"] == request["jobName"]
    ]
    if len(matches) != 1:
        raise RuntimeError(
            "Ambiguous submission has zero/multiple matches. "
            "Do not resubmit; inspect queue and stop duplicates."
        )
    job_id = str(matches[0]["jobId"])
    observed = batch.describe_jobs(jobs=[job_id])["jobs"]
    if len(observed) != 1:
        raise RuntimeError("Submission match disappeared; retain ambiguity")
    verify_submission(observed[0], request)
    return job_id


def verify_submission(job: dict[str, Any], request: dict[str, Any]) -> None:
    for key in ("jobName", "jobQueue", "jobDefinition", "parameters"):
        if job.get(key) != request[key]:
            raise RuntimeError(f"Discovered job has mismatched {key}; preserve ambiguity")
    expected_tags = request["tags"]
    if any(job.get("tags", {}).get(key) != value for key, value in expected_tags.items()):
        raise RuntimeError("Discovered job correlation tags differ; preserve ambiguity")


def submit_once(batch: Any, state: dict[str, Any], path: Path) -> str:
    if state.get("jobId"):
        return str(state["jobId"])
    if state["status"] != "PREPARED":
        return reconcile(batch, state)
    state["status"] = "SUBMITTING"
    save_json(path, state)
    try:
        return str(batch.submit_job(**state["submission"])["jobId"])
    except Exception:
        state["status"] = "SUBMISSION_UNKNOWN"
        save_json(path, state)
        raise


def stop_job(batch: Any, state: dict[str, Any], path: Path) -> dict[str, Any]:
    state["status"] = "STOPPING"
    save_json(path, state)
    job_id = state["jobId"]
    reason = "Bounded Blendfarm smoke stopped"
    batch.cancel_job(jobId=job_id, reason=reason)
    job = batch.describe_jobs(jobs=[job_id])["jobs"][0]
    if job["status"] not in TERMINAL:
        batch.terminate_job(jobId=job_id, reason=reason)
    return poll(batch, job_id, STOP_WAIT_SECONDS)


def run(args: Any) -> None:
    path = args.work_dir / "state.json"
    state = read_json(path)
    batch = client("batch", state["region"])
    job_id = submit_once(batch, state, path)
    stopping = state["status"] == "STOPPING"
    state.update({"jobId": job_id, "status": "STOPPING" if stopping else "SUBMITTED"})
    save_json(path, state)
    try:
        job = stop_job(batch, state, path) if stopping else poll(batch, job_id, WAIT_SECONDS)
    except (TimeoutError, KeyboardInterrupt):
        job = stop_job(batch, state, path)
    state["status"] = job["status"]
    save_json(path, state)
    save_json(args.work_dir / "batch-job.json", job)
    print(
        f"Batch {job['status']}; run collect for artifact/network evidence. "
        "Success is not an M01 gate by itself."
    )
