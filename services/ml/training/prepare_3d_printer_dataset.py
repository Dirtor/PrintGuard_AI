import argparse
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

from services.ml.features.common import encode_infill_pattern, encode_material
from services.ml.paths import PROCESSED_DATASET_PATH
from services.ml.training.dataset_io import (
    clean_manufacturing_dataset,
    load_manufacturing_dataset,
)
from services.ml.training.train_baseline import compute_risk_score


def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    """Legacy helper: cleaned dataset with encoded categoricals for older scripts."""
    cleaned = clean_manufacturing_dataset(df)
    encoded = cleaned.copy()
    encoded["material"] = encoded["material"].map(encode_material)
    encoded["infill_pattern"] = encoded["infill_pattern"].map(encode_infill_pattern)
    return encoded


def load_raw_data(raw_path: Path | None = None) -> pd.DataFrame:
    return load_manufacturing_dataset(raw_path)


def save_processed_data(df: pd.DataFrame, processed_path: Path) -> None:
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed_path, index=False)
    print(f"Saved processed CSV: {processed_path}")


def save_numpy_splits(
    df: pd.DataFrame,
    target_column: str,
    output_path: Path,
    test_size: float = 0.3,
    random_state: int = 1,
) -> None:
    if target_column not in df.columns:
        raise ValueError(f"Target column not found in dataframe: {target_column}")

    x = df.drop(columns=[target_column]).values
    y = df[target_column].values
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=test_size, random_state=random_state
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(
        output_path,
        x_train=x_train,
        x_test=x_test,
        y_train=y_train,
        y_test=y_test,
    )
    print(f"Saved NumPy split file: {output_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare manufacturing dataset for PrintGuard AI.")
    parser.add_argument(
        "--processed",
        type=Path,
        default=PROCESSED_DATASET_PATH,
        help="Path to save the cleaned CSV file.",
    )
    args = parser.parse_args()

    df = clean_manufacturing_dataset(load_manufacturing_dataset())
    df["risk_score"] = df.apply(compute_risk_score, axis=1)
    args.processed.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(args.processed, index=False)

    print(f"Saved processed CSV: {args.processed}")
    print("Dataset shape:", df.shape)
    print("\nPreview:")
    print(df.head(8).to_string(index=False))
    print("\nRisk score range:", round(df["risk_score"].min(), 1), "-", round(df["risk_score"].max(), 1))


if __name__ == "__main__":
    main()
