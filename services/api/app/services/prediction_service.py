from __future__ import annotations

import sys
import uuid
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[4]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.api.ml.printability import attach_printability
from services.api.ml.router import ModelRouter
from services.api.ml.specimen import (
    EXTRAPOLATION_RISK_POINT,
    adjust_confidence,
    build_geometry_context,
)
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
    slice_settings: dict | None = None,
) -> dict:
    resolved = resolve_storage_path(file_path)
    return run_prediction(
        str(resolved),
        job_id=job_id,
        print_params=print_params,
        slice_settings=slice_settings,
    )


def attach_mechanical(result: dict, print_params: dict) -> dict:
    """Attach nested mechanical estimates. Does not own top-level print risk."""
    material = str(print_params["material"]).lower()
    report = ModelRouter().predict(material, print_params)
    summary = dict(report["summary"])

    extracted = result.get("extracted_features") or result.get("features") or {}
    geometry_context = build_geometry_context(extracted)
    likeness = geometry_context["specimen_likeness"]
    summary["confidence"] = adjust_confidence(float(summary["confidence"]), likeness)

    risk_points = list(summary.get("risk_points") or [])
    if likeness != "high" and EXTRAPOLATION_RISK_POINT not in risk_points:
        risk_points.append(EXTRAPOLATION_RISK_POINT)
        risk_points = risk_points[:3]
    summary["risk_points"] = risk_points
    report = {**report, "summary": summary, "geometry_context": geometry_context}

    existing_model = result.get("model") or "unknown"
    if "mechanical-router-v1" in existing_model:
        model = existing_model
    else:
        model = f"{existing_model}+mechanical-router-v1"

    return {
        **result,
        "model": model,
        "mechanical": report,
        "geometry_context": geometry_context,
    }


def create_job_id() -> str:
    return f"JOB-{uuid.uuid4().hex[:12]}"
