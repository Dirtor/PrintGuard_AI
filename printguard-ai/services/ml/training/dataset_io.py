"""Load and clean the Selçuk / APMonitor FDM manufacturing dataset."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from services.ml.features.common import FEATURE_COLUMNS
from services.ml.paths import PROJECT_ROOT

MANUFACTURING_PATH = PROJECT_ROOT / "data" / "raw" / "manufacturing.csv"
FALLBACK_MANUFACTURING_PATH = PROJECT_ROOT / "data" / "test" / "uci_manufacturing.txt"

PRINT_PARAM_COLUMNS = [
    "layer_height",
    "wall_thickness",
    "infill_density",
    "infill_pattern",
    "nozzle_temperature",
    "bed_temperature",
    "print_speed",
    "material",
    "fan_speed",
]

QUALITY_COLUMNS = ["roughness", "tension_strenght", "elongation"]


def resolve_dataset_path(path: Path | None = None) -> Path:
    if path is not None:
        return path
    if MANUFACTURING_PATH.exists():
        return MANUFACTURING_PATH
    return FALLBACK_MANUFACTURING_PATH


def load_manufacturing_dataset(path: Path | None = None) -> pd.DataFrame:
    """Load comma-separated manufacturing data with unified column names."""
    dataset_path = resolve_dataset_path(path)
    if not dataset_path.exists():
        raise FileNotFoundError(f"Manufacturing dataset not found: {dataset_path}")

    df = pd.read_csv(dataset_path)
    if "tension_strength" in df.columns and "tension_strenght" not in df.columns:
        df = df.rename(columns={"tension_strength": "tension_strenght"})

    missing = set(PRINT_PARAM_COLUMNS + QUALITY_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Dataset missing columns: {sorted(missing)}")

    df = df.copy()
    df["layer_height"] = pd.to_numeric(df["layer_height"], errors="coerce")
    df["wall_thickness"] = pd.to_numeric(df["wall_thickness"], errors="coerce").round().astype(int)
    df["infill_density"] = pd.to_numeric(df["infill_density"], errors="coerce").round().astype(int)
    df["nozzle_temperature"] = pd.to_numeric(df["nozzle_temperature"], errors="coerce").round().astype(int)
    df["bed_temperature"] = pd.to_numeric(df["bed_temperature"], errors="coerce").round().astype(int)
    df["print_speed"] = pd.to_numeric(df["print_speed"], errors="coerce").round().astype(int)
    df["fan_speed"] = pd.to_numeric(df["fan_speed"], errors="coerce").round().astype(int)
    df["roughness"] = pd.to_numeric(df["roughness"], errors="coerce")
    df["tension_strenght"] = pd.to_numeric(df["tension_strenght"], errors="coerce")
    df["elongation"] = pd.to_numeric(df["elongation"], errors="coerce")
    df["material"] = df["material"].astype(str).str.strip().str.lower()
    df["infill_pattern"] = df["infill_pattern"].astype(str).str.strip().str.lower()
    return df


def clean_manufacturing_dataset(df: pd.DataFrame) -> pd.DataFrame:
    """Remove invalid rows while keeping realistic FDM parameter ranges."""
    cleaned = df.copy()
    cleaned = cleaned.dropna(subset=PRINT_PARAM_COLUMNS + QUALITY_COLUMNS)
    cleaned = cleaned[
        (cleaned["layer_height"] > 0)
        & (cleaned["layer_height"] <= 1.0)
        & (cleaned["wall_thickness"].between(1, 12))
        & (cleaned["infill_density"].between(0, 100))
        & (cleaned["nozzle_temperature"].between(150, 300))
        & (cleaned["bed_temperature"].between(0, 120))
        & (cleaned["print_speed"].between(1, 200))
        & (cleaned["fan_speed"].between(0, 100))
        & (cleaned["roughness"] >= 0)
        & (cleaned["material"].isin(["pla", "abs"]))
        & (cleaned["infill_pattern"].isin(["grid", "honeycomb"]))
    ]
    return cleaned.reset_index(drop=True)


def row_to_print_params(row: pd.Series) -> dict:
    return {
        "layer_height": float(row["layer_height"]),
        "wall_thickness": int(round(float(row["wall_thickness"]))),
        "infill_density": int(round(float(row["infill_density"]))),
        "infill_pattern": str(row["infill_pattern"]).strip().lower(),
        "nozzle_temperature": int(round(float(row["nozzle_temperature"]))),
        "bed_temperature": int(round(float(row["bed_temperature"]))),
        "print_speed": int(round(float(row["print_speed"]))),
        "material": str(row["material"]).strip().lower(),
        "fan_speed": int(round(float(row["fan_speed"]))),
    }


def build_feature_matrix(df: pd.DataFrame) -> pd.DataFrame:
    """Build model input features using the same normalization as inference."""
    from services.ml.features.common import normalize_features

    rows = [normalize_features(row_to_print_params(row)) for _, row in df.iterrows()]
    return pd.DataFrame(rows, columns=FEATURE_COLUMNS)
