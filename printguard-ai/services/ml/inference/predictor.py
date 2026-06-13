from __future__ import annotations

import numpy as np

from services.ml.features.common import FEATURE_COLUMNS, normalize_features
from services.ml.models.baseline_xgboost import load_model_bundle
from packages.shared.failure_types import FailureType


def _risk_status(score: float) -> str:
    if score < 40:
        return "Low Risk"
    if score < 70:
        return "Medium Risk"
    return "High Risk"


def _infer_failure_types(features: dict, risk_score: float) -> list[str]:
    material = features.get("material", 0)
    material_name = "pla" if material == 1 else "abs"
    layer_height = features.get("layer_height", 20.0)
    if layer_height > 1:
        layer_height /= 100.0

    failure_types: list[str] = []

    if features.get("bed_temperature", 65) < 50 or features.get("nozzle_temperature", 220) < 180:
        failure_types.append(FailureType.FIRST_LAYER.value.replace("_", " ").title())

    if features.get("print_speed", 40) > 70 or layer_height > 0.28:
        failure_types.append(FailureType.LAYER_SHIFT.value.replace("_", " ").title())

    if features.get("infill_density", 79) < 20:
        failure_types.append(FailureType.SUPPORT_COLLAPSE.value.replace("_", " ").title())

    if material_name == "abs" and risk_score >= 55:
        if FailureType.FIRST_LAYER.value.replace("_", " ").title() not in failure_types:
            failure_types.append("Warping")

    if not failure_types:
        failure_types = [
            FailureType.FIRST_LAYER.value.replace("_", " ").title(),
            FailureType.LAYER_SHIFT.value.replace("_", " ").title(),
            FailureType.SUPPORT_COLLAPSE.value.replace("_", " ").title(),
        ]

    return failure_types


def predict(features: dict) -> dict:
    """Run the baseline XGBoost model on normalized print features."""
    bundle = load_model_bundle()
    model = bundle["model"]

    normalized = normalize_features(features)
    vector = np.array([[normalized[column] for column in FEATURE_COLUMNS]], dtype=float)
    raw_score = float(model.predict(vector)[0])
    risk_score = int(np.clip(round(raw_score), 5, 100))

    return {
        "risk_score": risk_score,
        "status": _risk_status(risk_score),
        "failure_types": _infer_failure_types(normalized, risk_score),
        "features": normalized,
        "model": "baseline_xgboost",
    }
