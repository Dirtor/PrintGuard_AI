from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from services.ml.features.common import FEATURE_COLUMNS
from services.ml.models.baseline_xgboost import build_xgboost_model, save_model_bundle
from services.ml.paths import MODEL_PATH, PROCESSED_DATASET_PATH, RAW_DATASET_PATH
from services.ml.training.prepare_3d_printer_dataset import (
    load_raw_data,
    preprocess_data,
    save_processed_data,
)


def compute_risk_score(row: pd.Series) -> float:
    """Derive a 0-100 risk label from print quality outcomes in the dataset."""
    roughness = float(row.get("roughness", 0))
    tension = float(row.get("tension_strenght", 0))
    elongation = float(row.get("elongation", 0))

    rough_component = min(roughness / 100.0, 1.0)
    tension_component = 1.0 - min(tension / 200.0, 1.0)
    elongation_component = 1.0 - min(elongation / 8000.0, 1.0)

    risk = 100.0 * (
        0.45 * rough_component + 0.30 * tension_component + 0.25 * elongation_component
    )
    return float(np.clip(risk, 5.0, 100.0))


def load_training_frame(processed_path: Path = PROCESSED_DATASET_PATH) -> pd.DataFrame:
    if processed_path.exists():
        return pd.read_csv(processed_path)

    raw_df = load_raw_data(RAW_DATASET_PATH)
    processed = preprocess_data(raw_df)
    save_processed_data(processed, processed_path)
    return processed


def train_baseline(
    processed_path: Path = PROCESSED_DATASET_PATH,
    model_path: Path = MODEL_PATH,
    test_size: float = 0.3,
    random_state: int = 42,
) -> dict:
    df = load_training_frame(processed_path)
    df = df.copy()
    df["risk_score"] = df.apply(compute_risk_score, axis=1)

    x = df[FEATURE_COLUMNS].values
    y = df["risk_score"].values

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=test_size, random_state=random_state
    )

    model = build_xgboost_model()
    if getattr(model, "backend_name", "") != "xgboost":
        raise RuntimeError(
            "XGBoost is required for baseline training. "
            "Ensure xgboost is installed (Linux/CI) or run training in GitHub Actions."
        )
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    metrics = {
        "mae": float(mean_absolute_error(y_test, predictions)),
        "r2": float(r2_score(y_test, predictions)),
        "train_samples": int(len(x_train)),
        "test_samples": int(len(x_test)),
    }

    save_model_bundle(
        model,
        model_path=model_path,
        metadata={
            "metrics": metrics,
            "target": "risk_score",
            "backend": getattr(model, "backend_name", "unknown"),
        },
    )

    return {
        "status": "trained",
        "model_path": str(model_path),
        "metrics": metrics,
    }


if __name__ == "__main__":
    result = train_baseline()
    print("Baseline XGBoost training complete")
    print(f"Model saved to: {result['model_path']}")
    print(f"MAE: {result['metrics']['mae']:.2f}")
    print(f"R2: {result['metrics']['r2']:.4f}")
