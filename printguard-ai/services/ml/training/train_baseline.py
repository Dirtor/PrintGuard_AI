from pathlib import Path
from typing import Union

from .prepare_3d_printer_dataset import (
    load_raw_data,
    preprocess_data,
    save_processed_data,
    save_numpy_splits,
)


def train_baseline():
    """Placeholder for baseline training logic."""
    return {"status": "training started"}


def prepare_dataset(
    raw_path: Union[Path, str] = Path("data/raw/data.csv"),
    processed_path: Union[Path, str] = Path("data/processed/3d_printer_dataset.csv"),
    npz_path: Union[Path, str] = Path("data/processed/3d_printer_dataset.npz"),
    target_column: str = "material",
    test_size: float = 0.3,
    random_state: int = 1,
):
    raw_path = Path(raw_path)
    processed_path = Path(processed_path)
    npz_path = Path(npz_path)

    df_raw = load_raw_data(raw_path)
    df_processed = preprocess_data(df_raw)
    save_processed_data(df_processed, processed_path)
    save_numpy_splits(df_processed, target_column, npz_path, test_size, random_state)
    return df_processed


if __name__ == "__main__":
    prepare_dataset()
