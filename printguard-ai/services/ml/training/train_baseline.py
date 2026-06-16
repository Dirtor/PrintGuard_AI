from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from services.ml.features.common import FEATURE_COLUMNS
from services.ml.models.baseline_xgboost import build_xgboost_model, save_model_bundle
from services.ml.paths import MODEL_PATH, PROCESSED_DATASET_PATH
from services.ml.training.dataset_io import (
    build_feature_matrix,
    clean_manufacturing_dataset,
    load_manufacturing_dataset,
    row_to_print_params,
)


def compute_risk_score(row: pd.Series) -> float:
    """Derive a 0-100 risk label from measured print quality outcomes."""
    roughness = float(row.get("roughness", 0))
    tension = float(row.get("tension_strenght", row.get("tension_strength", 0)))
    elongation = float(row.get("elongation", 0))

    # Calibrated for APMonitor / Selçuk manufacturing.csv value ranges.
    rough_component = min(max(roughness, 0) / 350.0, 1.0)
    tension_component = 1.0 - min(max(tension, 0) / 40.0, 1.0)
    elongation_component = 1.0 - min(max(elongation, 0) / 3.5, 1.0)

    risk = 100.0 * (
        0.45 * rough_component + 0.30 * tension_component + 0.25 * elongation_component
    )
    return float(np.clip(risk, 5.0, 100.0))


def load_training_frame(processed_path: Path = PROCESSED_DATASET_PATH) -> pd.DataFrame:
    df = clean_manufacturing_dataset(load_manufacturing_dataset())
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed_path, index=False)
    return df


def train_baseline(
    processed_path: Path = PROCESSED_DATASET_PATH,
    model_path: Path = MODEL_PATH,
    test_size: float = 0.2,
    random_state: int = 42,
) -> dict:
    df = load_training_frame(processed_path)
    df = df.copy()
    df["risk_score"] = df.apply(compute_risk_score, axis=1)

    feature_frame = build_feature_matrix(df)
    x = feature_frame[FEATURE_COLUMNS].values
    y = df["risk_score"].values

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=test_size, random_state=random_state
    )

    model = build_xgboost_model()
    backend = getattr(model, "backend_name", "unknown")
    model.fit(x_train, y_train)

    predictions = model.predict(x_test)
    metrics = {
        "mae": float(mean_absolute_error(y_test, predictions)),
        "r2": float(r2_score(y_test, predictions)) if len(y_test) > 1 else 0.0,
        "train_samples": int(len(x_train)),
        "test_samples": int(len(x_test)),
        "dataset_rows": int(len(df)),
        "backend": backend,
    }

    save_model_bundle(
        model,
        model_path=model_path,
        metadata={
            "metrics": metrics,
            "target": "risk_score",
            "backend": backend,
            "feature_source": "normalize_features",
        },
    )

    return {
        "status": "trained",
        "model_path": str(model_path),
        "metrics": metrics,
    }


def print_params_from_row(row: pd.Series) -> dict:
    return row_to_print_params(row)


if __name__ == "__main__":
    result = train_baseline()
    print("Baseline training complete")
    print(f"Model saved to: {result['model_path']}")
    print(f"Dataset rows: {result['metrics']['dataset_rows']}")
    print(f"Backend: {result['metrics']['backend']}")
    print(f"MAE: {result['metrics']['mae']:.2f}")
    print(f"R2: {result['metrics']['r2']:.4f}")
