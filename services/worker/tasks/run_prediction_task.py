from __future__ import annotations

from celery import shared_task

from services.worker.tasks.run_prediction import run_prediction as _run_prediction


@shared_task(name="printguard.run_prediction")
def run_prediction_task(
    file_path: str,
    job_id: str | None = None,
    print_params: dict | None = None,
) -> dict:
    return _run_prediction(file_path, job_id=job_id, print_params=print_params)
