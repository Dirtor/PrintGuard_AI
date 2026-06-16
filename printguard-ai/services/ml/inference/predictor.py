from __future__ import annotations

import numpy as np

from services.ml.features.common import FEATURE_COLUMNS, normalize_features
from services.ml.inference.failure_inference import infer_failure_categories, infer_failure_types
from services.ml.models.baseline_xgboost import load_model_bundle


def _risk_status(score: float) -> str:
    if score < 40:
        return "Low Risk"
    if score < 70:
        return "Medium Risk"
    return "High Risk"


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
        "failure_types": infer_failure_types(normalized, risk_score),
        "failure_categories": infer_failure_categories(normalized, risk_score),
        "features": normalized,
        "model": "baseline_xgboost",
    }
