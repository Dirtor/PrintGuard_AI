from __future__ import annotations

import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.ml.paths import STORAGE_ROOT
from services.worker.tasks.run_prediction import run_prediction


def resolve_storage_path(file_path: str) -> Path:
    path = Path(file_path)
    if path.is_absolute():
        resolved = path
    else:
        resolved = PROJECT_ROOT / path

    resolved = resolved.resolve()
    storage_root = STORAGE_ROOT.resolve()

    if storage_root not in resolved.parents and resolved != storage_root:
        raise ValueError("File path must stay within the storage directory")

    if not resolved.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    return resolved


def execute_prediction(
    file_path: str,
    job_id: str | None = None,
    print_params: dict | None = None,
) -> dict:
    resolved = resolve_storage_path(file_path)
    return run_prediction(str(resolved), job_id=job_id, print_params=print_params)


def create_job_id() -> str:
    return f"JOB-{uuid.uuid4().hex[:12]}"
