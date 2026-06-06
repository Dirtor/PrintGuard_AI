import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report
from sklearn.model_selection import train_test_split
from sklearn.neighbors import KNeighborsClassifier

from services.ml.training.prepare_3d_printer_dataset import (
    load_raw_data,
    preprocess_data,
    save_processed_data,
    save_numpy_splits,
)


def load_or_prepare_dataset(raw_path: Path, processed_path: Path, npz_path: Path) -> pd.DataFrame:
    if processed_path.exists():
        df = pd.read_csv(processed_path)
        print(f"Loaded processed dataset from {processed_path}")
    else:
        raw_df = load_raw_data(raw_path)
        df = preprocess_data(raw_df)
        save_processed_data(df, processed_path)
        save_numpy_splits(df, "material", npz_path)
        print(f"Processed dataset saved to {processed_path}")
    return df


def train_classifier(
    df: pd.DataFrame,
    target_column: str = "material",
    test_size: float = 0.3,
    random_state: int = 1,
    n_neighbors: int = 3,
    model_path: Path = Path("data/processed/material_classifier.joblib"),
) -> dict:
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found in dataset")

    X = df.drop(columns=[target_column]).values
    y = df[target_column].values

    stratify = y if len(np.unique(y)) > 1 and all(np.bincount(y) > 1) else None
    x_train, x_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=stratify
    )

    model = KNeighborsClassifier(n_neighbors=n_neighbors)
    model.fit(x_train, y_train)

    y_pred = model.predict(x_test)
    accuracy = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred, zero_division=0)

    model_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_path)

    return {
        "model_path": str(model_path),
        "accuracy": float(accuracy),
        "classification_report": report,
        "x_test_shape": x_test.shape,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Train a 3D printer material classification model.")
    parser.add_argument("--raw", type=Path, default=Path("data/raw/data.csv"), help="Raw CSV path")
    parser.add_argument("--processed", type=Path, default=Path("data/processed/3d_printer_dataset.csv"), help="Processed CSV path")
    parser.add_argument("--npz", type=Path, default=Path("data/processed/3d_printer_dataset.npz"), help="Saved NumPy split path")
    parser.add_argument("--model", type=Path, default=Path("data/processed/material_classifier.joblib"), help="Model output path")
    parser.add_argument("--test-size", type=float, default=0.3, help="Test set fraction")
    parser.add_argument("--random-state", type=int, default=1, help="Random state for splitting")
    parser.add_argument("--n-neighbors", type=int, default=3, help="Number of neighbors for KNN")
    args = parser.parse_args()

    df = load_or_prepare_dataset(args.raw, args.processed, args.npz)
    result = train_classifier(
        df,
        test_size=args.test_size,
        random_state=args.random_state,
        n_neighbors=args.n_neighbors,
        model_path=args.model,
    )

    print("Training complete")
    print(f"Model saved to: {result['model_path']}")
    print(f"Accuracy: {result['accuracy']:.4f}")
    print("Classification report:\n")
    print(result["classification_report"])


if __name__ == "__main__":
    main()
