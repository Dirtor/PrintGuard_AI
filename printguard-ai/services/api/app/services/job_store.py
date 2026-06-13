from __future__ import annotations

from datetime import datetime
from threading import Lock
from typing import Any


class JobStore:
    def __init__(self) -> None:
        self._jobs: dict[str, dict[str, Any]] = {}
        self._lock = Lock()

    def create(self, job_id: str, file_path: str, file_name: str) -> dict[str, Any]:
        job = {
            "job_id": job_id,
            "file_path": file_path,
            "file_name": file_name,
            "status": "pending",
            "created_at": datetime.utcnow().isoformat(),
            "result": None,
            "error": None,
        }
        with self._lock:
            self._jobs[job_id] = job
        return job

    def mark_running(self, job_id: str) -> None:
        with self._lock:
            self._jobs[job_id]["status"] = "running"

    def complete(self, job_id: str, result: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            job["status"] = "completed"
            job["completed_at"] = datetime.utcnow().isoformat()
            job["result"] = result
        return job

    def fail(self, job_id: str, error: str) -> dict[str, Any]:
        with self._lock:
            job = self._jobs[job_id]
            job["status"] = "failed"
            job["completed_at"] = datetime.utcnow().isoformat()
            job["error"] = error
        return job

    def get(self, job_id: str) -> dict[str, Any] | None:
        with self._lock:
            job = self._jobs.get(job_id)
            return dict(job) if job else None

    def list_jobs(self) -> list[dict[str, Any]]:
        with self._lock:
            return sorted(
                [dict(job) for job in self._jobs.values()],
                key=lambda item: item["created_at"],
                reverse=True,
            )


job_store = JobStore()
