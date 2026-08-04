#!/usr/bin/env python3
"""Train per-material mechanical-property regressors and write routing/meta artifacts."""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.metrics import r2_score
from sklearn.model_selection import KFold, cross_val_score
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

from services.api.ml.constants import (
    ALGOS,
    DEFAULT_ROUTING,
    FEATURE_COLUMNS,
    METRIC_LABELS,
    METRIC_UNITS,
    METRICS,
    MATERIALS,
)

CSV = ROOT / "data/datasets/mechanical_properties.csv"
OUT = ROOT / "storage/models"

# Five-fold R² needs at least two real holdout rows per fold to be meaningful.
MIN_REAL_VALIDATION_ROWS = 10
REAL_DATA_SOURCES = frozenset(
    {
        "open_fdm_3d_printer_dataset",
        "s00170-025-16359-0_table2",
    }
)
SYNTHETIC_DATA_SOURCES = frozenset({"synthetic_s41598_ranges"})

ALGO_CTORS = {
    "knn": lambda: KNeighborsRegressor(n_neighbors=5),
    "extra_trees": lambda: ExtraTreesRegressor(n_estimators=200, random_state=42),
    "gradient_boosting": lambda: GradientBoostingRegressor(random_state=42),
    "random_forest": lambda: RandomForestRegressor(n_estimators=200, random_state=42),
    "decision_tree": lambda: DecisionTreeRegressor(random_state=42),
}

# Literature-typical starting points; overridden by dataset p20/p80 when enough rows exist.
DEFAULT_REFERENCE: dict[str, dict[str, dict[str, float]]] = {
    "pla": {
        "tensile_strength": {"low": 40.0, "high": 70.0},
        "elongation": {"low": 2.0, "high": 10.0},
        "hardness": {"low": 70.0, "high": 90.0},
        "impact": {"low": 10.0, "high": 30.0},
        "load_at_peak": {"low": 800.0, "high": 2000.0},
        "reduction_area": {"low": 5.0, "high": 25.0},
    },
    "abs": {
        "tensile_strength": {"low": 30.0, "high": 55.0},
        "elongation": {"low": 3.0, "high": 20.0},
        "hardness": {"low": 65.0, "high": 85.0},
        "impact": {"low": 15.0, "high": 40.0},
        "load_at_peak": {"low": 700.0, "high": 1800.0},
        "reduction_area": {"low": 5.0, "high": 30.0},
    },
    "petg": {
        "tensile_strength": {"low": 35.0, "high": 60.0},
        "elongation": {"low": 5.0, "high": 25.0},
        "hardness": {"low": 60.0, "high": 80.0},
        "impact": {"low": 15.0, "high": 45.0},
        "load_at_peak": {"low": 750.0, "high": 1900.0},
        "reduction_area": {"low": 5.0, "high": 30.0},
    },
}


def build_xy(df: pd.DataFrame, metric: str) -> tuple[pd.DataFrame, pd.Series]:
    d = df.dropna(subset=[metric]).copy()
    d["infill_pattern"] = d["infill_pattern"].str.lower()
    x = pd.DataFrame(
        {
            "layer_height": d["layer_height"],
            "wall_thickness": d["wall_thickness"],
            "infill_density": d["infill_density"],
            "infill_pattern_grid": (d["infill_pattern"] == "grid").astype(float),
            "infill_pattern_honeycomb": (d["infill_pattern"] == "honeycomb").astype(
                float
            ),
            "print_speed": d["print_speed"],
            "nozzle_temperature": d["nozzle_temperature"],
            "bed_temperature": d["bed_temperature"],
            "fan_speed": d["fan_speed"],
        }
    )
    y = d[metric].astype(float)
    return x[FEATURE_COLUMNS], y


def target_provenance_counts(df: pd.DataFrame, metric: str) -> dict[str, int]:
    labeled = df.dropna(subset=[metric])
    if "source" not in labeled:
        return {"real": 0, "synthetic": 0}
    sources = labeled["source"].fillna("").astype(str).str.lower()
    real, synthetic = evidence_source_masks(sources)
    return {"real": int(real.sum()), "synthetic": int(synthetic.sum())}


def evidence_source_masks(sources: pd.Series) -> tuple[pd.Series, pd.Series]:
    known_sources = REAL_DATA_SOURCES | SYNTHETIC_DATA_SOURCES
    unknown_sources = sorted(set(sources.unique()) - known_sources)
    if unknown_sources:
        raise ValueError(
            "Unknown mechanical data source(s): " + ", ".join(unknown_sources)
        )
    return sources.isin(REAL_DATA_SOURCES), sources.isin(SYNTHETIC_DATA_SOURCES)


def should_promote(real_target_rows: int, real_validation_r2: float | None) -> bool:
    return bool(
        real_target_rows >= MIN_REAL_VALIDATION_ROWS
        and real_validation_r2 is not None
        and math.isfinite(real_validation_r2)
        and real_validation_r2 > 0.0
    )


def combined_recipe_real_validation_r2(
    df: pd.DataFrame, metric: str, algo: str
) -> float | None:
    """Score the served training recipe using out-of-fold predictions on real rows."""
    labeled = df.dropna(subset=[metric]).copy()
    if "source" not in labeled:
        return None
    sources = labeled["source"].fillna("").astype(str).str.lower()
    real_sources, _ = evidence_source_masks(sources)
    real_positions = np.flatnonzero(real_sources.to_numpy())
    if len(real_positions) < MIN_REAL_VALIDATION_ROWS:
        return None

    x, y = build_xy(labeled, metric)
    predictions = np.empty(len(real_positions), dtype=float)
    splitter = KFold(n_splits=5, shuffle=True, random_state=42)
    all_positions = np.arange(len(y))

    for _, validation_offsets in splitter.split(real_positions):
        validation_positions = real_positions[validation_offsets]
        training_positions = np.setdiff1d(
            all_positions, validation_positions, assume_unique=True
        )
        model = make_pipeline(algo)
        model.fit(x.iloc[training_positions], y.iloc[training_positions])
        predictions[validation_offsets] = model.predict(x.iloc[validation_positions])

    return float(r2_score(y.iloc[real_positions], predictions))


def make_pipeline(algo: str) -> Pipeline:
    num = [c for c in FEATURE_COLUMNS if not c.startswith("infill_pattern_")]
    pre = ColumnTransformer(
        [("num", StandardScaler(), num)],
        remainder="passthrough",
    )
    return Pipeline([("pre", pre), ("model", ALGO_CTORS[algo]())])


def derive_reference(y: pd.Series, material: str, metric: str) -> dict[str, float]:
    fallback = DEFAULT_REFERENCE[material][metric]
    if len(y) < 5:
        return fallback
    low = float(y.quantile(0.2))
    high = float(y.quantile(0.8))
    if low >= high:
        return fallback
    return {"low": round(low, 2), "high": round(high, 2)}


def train_models(dataset_path: Path = CSV, output_root: Path = OUT) -> dict:
    df = pd.read_csv(dataset_path)
    df["material"] = df["material"].str.lower()
    meta: dict = {}
    output_root.mkdir(parents=True, exist_ok=True)
    for material in MATERIALS:
        mdf = df[df["material"] == material]
        meta[material] = {}
        for metric in METRICS:
            x, y = build_xy(mdf, metric)
            if len(y) < 5:
                continue
            provenance = target_provenance_counts(mdf, metric)
            meta[material][metric] = {
                "unit": METRIC_UNITS[metric],
                "label": METRIC_LABELS[metric],
                "r2": {},
                "real_validation_r2": {},
                "promoted": {},
                "target_rows": provenance,
                "promotion_min_real_rows": MIN_REAL_VALIDATION_ROWS,
                "reference": derive_reference(y, material, metric),
            }
            for algo in ALGOS:
                pipe = make_pipeline(algo)
                scores = cross_val_score(pipe, x, y, cv=min(5, len(y)), scoring="r2")
                real_r2 = combined_recipe_real_validation_r2(mdf, metric, algo)
                pipe.fit(x, y)
                dest = output_root / material / metric
                dest.mkdir(parents=True, exist_ok=True)
                joblib.dump(pipe, dest / f"{algo}.joblib")
                meta[material][metric]["r2"][algo] = float(scores.mean())
                meta[material][metric]["real_validation_r2"][algo] = real_r2
                meta[material][metric]["promoted"][algo] = should_promote(
                    provenance["real"], real_r2
                )
    (output_root / "routing.json").write_text(
        json.dumps(DEFAULT_ROUTING, indent=2) + "\n"
    )
    (output_root / "metrics_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Train experimental mechanical-property models."
    )
    parser.add_argument("--dataset", type=Path, default=CSV)
    parser.add_argument("--output", type=Path, default=OUT)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    train_models(args.dataset, args.output)
    print("Wrote models to", args.output)


if __name__ == "__main__":
    main()
