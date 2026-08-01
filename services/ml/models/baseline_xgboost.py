from __future__ import annotations

from pathlib import Path
from typing import Any

import joblib

from services.ml.features.common import FEATURE_COLUMNS
from services.ml.paths import MODEL_PATH


def _import_xgboost():
    from xgboost import XGBRegressor

    return XGBRegressor, "xgboost"


def _import_fallback_regressor():
    from sklearn.ensemble import GradientBoostingRegressor

    return GradientBoostingRegressor, "sklearn_gradient_boosting"


def build_xgboost_model(**kwargs):
    try:
        Regressor, backend = _import_xgboost()
    except Exception:
        Regressor, backend = _import_fallback_regressor()

    if backend == "xgboost":
        params = {
            "n_estimators": 120,
            "max_depth": 4,
            "learning_rate": 0.08,
            "subsample": 0.9,
            "colsample_bytree": 0.9,
            "objective": "reg:squarederror",
            "random_state": 42,
        }
        params.update(kwargs)
        model = Regressor(**params)
    else:
        params = {
            "n_estimators": 120,
            "max_depth": 4,
            "learning_rate": 0.08,
            "subsample": 0.9,
            "random_state": 42,
        }
        params.update(kwargs)
        model = Regressor(**params)

    model.backend_name = backend
    return model


def save_model_bundle(
    model,
    model_path: Path = MODEL_PATH,
    metadata: dict[str, Any] | None = None,
) -> Path:
    model_path.parent.mkdir(parents=True, exist_ok=True)
    bundle = {
        "model": model,
        "feature_columns": FEATURE_COLUMNS,
        "metadata": metadata or {},
        "backend": getattr(model, "backend_name", "unknown"),
    }
    joblib.dump(bundle, model_path)
    return model_path


def load_model_bundle(model_path: Path = MODEL_PATH) -> dict[str, Any]:
    if not model_path.exists():
        raise FileNotFoundError(
            f"Baseline model not found at {model_path}. "
            "Run: python -m services.ml.training.train_baseline"
        )
    return joblib.load(model_path)
