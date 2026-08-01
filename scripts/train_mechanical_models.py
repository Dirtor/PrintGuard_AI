#!/usr/bin/env python3
"""Train per-material mechanical-property regressors and write routing/meta artifacts."""

from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import (
    ExtraTreesRegressor,
    GradientBoostingRegressor,
    RandomForestRegressor,
)
from sklearn.model_selection import cross_val_score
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

ROOT = Path(__file__).resolve().parents[1]
CSV = ROOT / "data/datasets/mechanical_properties.csv"
OUT = ROOT / "storage/models"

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


def main() -> None:
    df = pd.read_csv(CSV)
    df["material"] = df["material"].str.lower()
    meta: dict = {}
    OUT.mkdir(parents=True, exist_ok=True)
    for material in MATERIALS:
        mdf = df[df["material"] == material]
        meta[material] = {}
        for metric in METRICS:
            x, y = build_xy(mdf, metric)
            if len(y) < 5:
                continue
            meta[material][metric] = {
                "unit": METRIC_UNITS[metric],
                "label": METRIC_LABELS[metric],
                "r2": {},
                "reference": derive_reference(y, material, metric),
            }
            for algo in ALGOS:
                pipe = make_pipeline(algo)
                scores = cross_val_score(pipe, x, y, cv=min(5, len(y)), scoring="r2")
                pipe.fit(x, y)
                dest = OUT / material / metric
                dest.mkdir(parents=True, exist_ok=True)
                joblib.dump(pipe, dest / f"{algo}.joblib")
                meta[material][metric]["r2"][algo] = float(scores.mean())
    (OUT / "routing.json").write_text(json.dumps(DEFAULT_ROUTING, indent=2) + "\n")
    (OUT / "metrics_meta.json").write_text(json.dumps(meta, indent=2) + "\n")
    print("Wrote models to", OUT)


if __name__ == "__main__":
    main()
