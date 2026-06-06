import argparse
from pathlib import Path

import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split


def load_raw_data(raw_path: Path) -> pd.DataFrame:
    if not raw_path.exists():
        raise FileNotFoundError(f"Raw dataset not found: {raw_path}")

    df = pd.read_csv(raw_path, sep=";")
    return df


def preprocess_data(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()

    # Make layer height and elongation easier to interpret as percentages / scaled units
    if "layer_height" in df.columns:
        df["layer_height"] = df["layer_height"] * 100
    if "elongation" in df.columns:
        df["elongation"] = df["elongation"] * 100

    if "material" in df.columns:
        df["material"] = df["material"].str.strip().str.lower().map({"abs": 0, "pla": 1})
    if "infill_pattern" in df.columns:
        df["infill_pattern"] = df["infill_pattern"].str.strip().str.lower().map({"grid": 0, "honeycomb": 1})

    return df


def save_processed_data(df: pd.DataFrame, processed_path: Path) -> None:
    processed_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(processed_path, index=False)
    print(f"Saved processed CSV: {processed_path}")


def save_numpy_splits(df: pd.DataFrame, target_column: str, output_path: Path, test_size: float = 0.3, random_state: int = 1) -> None:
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


def summarize(df: pd.DataFrame) -> None:
    print("Dataset shape:", df.shape)
    print("Columns:", list(df.columns))
    print("\nPreview:")
    print(df.head(8).to_string(index=False))
    print("\nValue counts for encoded columns:")
    for col in ["material", "infill_pattern"]:
        if col in df.columns:
            print(f"\n{col}:\n{df[col].value_counts(dropna=False)}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare 3D printer dataset for PrintGuard AI.")
    parser.add_argument(
        "--raw", type=Path, default=Path("data/raw/data.csv"),
        help="Path to the raw CSV file."
    )
    parser.add_argument(
        "--processed", type=Path, default=Path("data/processed/3d_printer_dataset.csv"),
        help="Path to save the processed CSV file."
    )
    parser.add_argument(
        "--npz", type=Path, default=Path("data/processed/3d_printer_dataset.npz"),
        help="Path to save the train/test split NumPy archive."
    )
    parser.add_argument(
        "--target", type=str, default="material",
        help="Target column for the NumPy train/test split."
    )
    parser.add_argument(
        "--test-size", type=float, default=0.3,
        help="Test set fraction for the train/test split."
    )
    args = parser.parse_args()

    df_raw = load_raw_data(args.raw)
    df_processed = preprocess_data(df_raw)
    save_processed_data(df_processed, args.processed)
    save_numpy_splits(df_processed, args.target, args.npz, args.test_size)
    summarize(df_processed)


if __name__ == "__main__":
    main()
