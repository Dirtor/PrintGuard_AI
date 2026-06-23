from __future__ import annotations

import numpy as np

from services.ml.features.common import FEATURE_COLUMNS, normalize_features
from services.ml.inference.failure_inference import analyze_failures, infer_failure_categories
from services.ml.models.baseline_xgboost import load_model_bundle


def _risk_status(score: float) -> str:
    if score < 40:
        return "Low Risk"
    if score < 70:
        return "Medium Risk"
    return "High Risk"


def predict(features: dict, context: dict | None = None) -> dict:
    """Run the baseline XGBoost model on normalized print features."""
    bundle = load_model_bundle()
    model = bundle["model"]

    normalized = normalize_features(features)
    inference_context = {**normalized, **(context or {})}
    vector = np.array([[normalized[column] for column in FEATURE_COLUMNS]], dtype=float)
    raw_score = float(model.predict(vector)[0])
    risk_score = int(np.clip(round(raw_score), 5, 100))

    failure_analysis = analyze_failures(inference_context, risk_score)

    return {
        "risk_score": risk_score,
        "status": _risk_status(risk_score),
        "failure_analysis": failure_analysis,
        "failure_types": [item["type"] for item in failure_analysis],
        "failure_categories": infer_failure_categories(inference_context, risk_score),
        "features": normalized,
        "model": "baseline_xgboost",
    }
