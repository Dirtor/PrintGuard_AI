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

LEVEL_SCORE = {"low": 25, "medium": 55, "high": 85}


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


def _status_for_score(risk_score: int) -> str:
    if risk_score < 40:
        return "Low Risk"
    if risk_score < 70:
        return "Medium Risk"
    return "High Risk"


def attach_mechanical(result: dict, print_params: dict) -> dict:
    """Run ModelRouter and merge mechanical summary into legacy predict fields.

    Raises FileNotFoundError when no mechanical models are available.
    Mechanical metric values stay print-params-only; STL only adjusts confidence.
    """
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

    risk_score = LEVEL_SCORE[summary["risk_level"]]

    failure_reasons = list(
        dict.fromkeys(risk_points + list(result.get("failure_reasons") or []))
    )
    if not failure_reasons:
        failure_reasons = ["No major mechanical risk flags"]

    recommendations = list(
        dict.fromkeys(
            [
                "Review detailed mechanical report for metric-level predictions",
                "Models auto-selected by material",
                *list(result.get("recommendations") or []),
            ]
        )
    )

    existing_model = result.get("model") or "unknown"
    if "mechanical-router-v1" in existing_model:
        model = existing_model
    else:
        model = f"{existing_model}+mechanical-router-v1"

    return {
        **result,
        "risk_score": risk_score,
        "status": _status_for_score(risk_score),
        "failure_reasons": failure_reasons,
        "recommendations": recommendations,
        "model": model,
        "mechanical": report,
        "geometry_context": geometry_context,
    }


def create_job_id() -> str:
    return f"JOB-{uuid.uuid4().hex[:12]}"
