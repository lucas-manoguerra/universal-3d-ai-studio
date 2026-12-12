"""Small JSON-backed job registry for local, restart-safe status tracking."""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

VALID_STATES = {"queued", "running", "completed", "failed", "cancelled"}
JOB_ID_PATTERN = re.compile(r"^job_[a-f0-9]{12}$")


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _job_file(runtime_dir: str | Path, job_id: str) -> Path:
    if not JOB_ID_PATTERN.fullmatch(job_id):
        raise ValueError("Invalid job ID format.")
    return Path(runtime_dir).expanduser().resolve() / "jobs" / f"{job_id}.json"


def create_job(runtime_dir: str | Path, job_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    jobs_dir = Path(runtime_dir).expanduser().resolve() / "jobs"
    jobs_dir.mkdir(parents=True, exist_ok=True)
    now = _now()
    job = {
        "job_id": f"job_{uuid.uuid4().hex[:12]}",
        "job_type": job_type,
        "status": "queued",
        "created_at": now,
        "updated_at": now,
        "payload": payload,
        "result": None,
        "error": None,
    }
    _write_job(jobs_dir, job)
    return job


def get_job(runtime_dir: str | Path, job_id: str) -> dict[str, Any]:
    path = _job_file(runtime_dir, job_id)
    if not path.is_file():
        raise FileNotFoundError(f"Job not found: {job_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def update_job(runtime_dir: str | Path, job_id: str, status: str, *,
               result: dict[str, Any] | None = None,
               error: str | None = None) -> dict[str, Any]:
    if status not in VALID_STATES:
        raise ValueError(f"Invalid job status: {status}")
    job = get_job(runtime_dir, job_id)
    job.update(status=status, updated_at=_now(), result=result, error=error)
    _write_job(Path(runtime_dir).expanduser().resolve() / "jobs", job)
    return job


def _write_job(directory: Path, job: dict[str, Any]) -> None:
    target = directory / f"{job['job_id']}.json"
    temporary = target.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(job, indent=2) + "\n", encoding="utf-8")
    temporary.replace(target)
