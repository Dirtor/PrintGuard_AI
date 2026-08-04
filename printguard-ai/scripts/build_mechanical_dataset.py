#!/usr/bin/env python3
"""Assemble data/datasets/mechanical_properties.csv from open FDM rows + paper-range synthesis.

Real sources maximized first; synthetic rows fill PETG and missing multi-target coverage
by resampling within published Scientific Reports 2026 (s41598-026-49134-6) ranges and
related FDM parameter bounds. See data/datasets/SOURCES.md.
"""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OPEN_CSV = ROOT / "data" / "processed" / "3d_printer_dataset.csv"
OUT_CSV = ROOT / "data" / "datasets" / "mechanical_properties.csv"

COLUMNS = [
    "material",
    "layer_height",
    "wall_thickness",
    "infill_density",
    "infill_pattern",
    "print_speed",
    "nozzle_temperature",
    "bed_temperature",
    "fan_speed",
    "load_at_peak",
    "tensile_strength",
    "reduction_area",
    "elongation",
    "hardness",
    "impact",
    "source",
]

# Tensile distributions from Sci Reports 2026 Table 3 (load in kN → stored as N).
TENSILE_STATS = {
    "pla": {
        "load_at_peak_kn": (3.01, 3.65, 3.99, 4.53, 4.96),
        "tensile_strength": (25.10, 30.40, 33.25, 37.77, 41.33),
        "reduction_area": (1.83, 6.73, 9.05, 11.54, 16.75),
        "elongation": (1.50, 2.50, 3.25, 4.33, 5.00),
    },
    "abs": {
        "load_at_peak_kn": (3.12, 3.46, 3.57, 3.69, 3.98),
        "tensile_strength": (26.00, 28.83, 29.75, 30.71, 33.17),
        "reduction_area": (1.83, 6.97, 9.35, 11.74, 16.75),
        "elongation": (1.50, 2.58, 3.33, 4.33, 5.00),
    },
    "petg": {
        "load_at_peak_kn": (3.12, 3.58, 3.75, 3.82, 3.98),
        "tensile_strength": (26.00, 29.83, 31.25, 31.83, 33.17),
        "reduction_area": (1.83, 6.58, 10.09, 13.21, 21.80),
        "elongation": (1.33, 2.67, 3.17, 4.37, 5.33),
    },
}

# Hardness/impact: paper reports Vickers / (J/A); schema uses Shore D / kJ/m^2.
# Numeric envelopes kept near Sci Reports Tables 4–5 magnitudes, mapped to schema units.
HARDNESS_IMPACT = {
    "pla": {"hardness": (72.0, 78.0, 84.0), "impact": (10.0, 20.0, 30.0)},
    "abs": {"hardness": (68.0, 75.0, 82.0), "impact": (5.0, 20.0, 31.0)},
    "petg": {"hardness": (65.0, 72.0, 80.0), "impact": (11.0, 23.6, 28.5)},
}

# Default print settings aligned with Sci Reports G-code (0.4 mm LH) + typical FDM.
DEFAULT_PRINT = {
    "pla": {
        "layer_height": 0.2,
        "wall_thickness": 2.0,
        "print_speed": 50.0,
        "nozzle_temperature": 210.0,
        "bed_temperature": 60.0,
        "fan_speed": 100.0,
    },
    "abs": {
        "layer_height": 0.2,
        "wall_thickness": 2.0,
        "print_speed": 50.0,
        "nozzle_temperature": 240.0,
        "bed_temperature": 90.0,
        "fan_speed": 0.0,
    },
    "petg": {
        "layer_height": 0.2,
        "wall_thickness": 2.0,
        "print_speed": 50.0,
        "nozzle_temperature": 235.0,
        "bed_temperature": 80.0,
        "fan_speed": 50.0,
    },
}

# Visible experimental rows from Ogunsanya et al. 2025 Table 2 (PLA only).
# Columns: layer, orientation(unused), bed, nozzle, speed, dim_acc, porosity, tensile.
OGUNSANYA_PLA_ROWS = [
    (0.2, 0, 30, 160, 25, 29.0),
    (0.2, 0, 30, 180, 50, 33.5),
    (0.2, 0, 30, 200, 75, 30.5),
    (0.2, 0, 60, 160, 50, 29.5),
    (0.2, 0, 60, 180, 75, 32.5),
    (0.6, 90, 60, 180, 25, 23.0),
    (0.6, 90, 60, 200, 50, 25.0),
    (0.6, 90, 90, 160, 25, 20.0),
    (0.6, 90, 90, 180, 50, 22.0),
    (0.6, 90, 90, 200, 75, 20.0),
]


def _clip_quantile(rng: np.random.Generator, lo: float, q25: float, med: float, q75: float, hi: float) -> float:
    """Sample roughly within published quartile envelope."""
    u = rng.random()
    if u < 0.25:
        return float(rng.uniform(lo, q25))
    if u < 0.5:
        return float(rng.uniform(q25, med))
    if u < 0.75:
        return float(rng.uniform(med, q75))
    return float(rng.uniform(q75, hi))


def _tri(rng: np.random.Generator, lo: float, mid: float, hi: float) -> float:
    return float(rng.triangular(lo, mid, hi))


def load_open_fdm_rows() -> list[dict[str, Any]]:
    df = pd.read_csv(OPEN_CSV)
    rows: list[dict[str, Any]] = []
    for _, r in df.iterrows():
        material = str(r["material"]).strip().lower()
        if material not in {"pla", "abs"}:
            continue
        rows.append(
            {
                "material": material,
                "layer_height": float(r["layer_height"]),
                "wall_thickness": float(r["wall_thickness"]),
                "infill_density": float(r["infill_density"]),
                "infill_pattern": str(r["infill_pattern"]).strip().lower(),
                "print_speed": float(r["print_speed"]),
                "nozzle_temperature": float(r["nozzle_temperature"]),
                "bed_temperature": float(r["bed_temperature"]),
                "fan_speed": float(r["fan_speed"]),
                "load_at_peak": np.nan,
                "tensile_strength": float(r["tension_strenght"]),
                "reduction_area": np.nan,
                "elongation": float(r["elongation"]),
                "hardness": np.nan,
                "impact": np.nan,
                "source": "open_fdm_3d_printer_dataset",
            }
        )
    return rows


def load_ogunsanya_pla_rows() -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for layer, _orient, bed, nozzle, speed, tensile in OGUNSANYA_PLA_ROWS:
        rows.append(
            {
                "material": "pla",
                "layer_height": float(layer),
                "wall_thickness": 2.0,
                "infill_density": 100.0,  # dog-bone solid sections; paper varied other params
                "infill_pattern": "grid",
                "print_speed": float(speed),
                "nozzle_temperature": float(nozzle),
                "bed_temperature": float(bed),
                "fan_speed": 100.0,
                "load_at_peak": np.nan,
                "tensile_strength": float(tensile),
                "reduction_area": np.nan,
                "elongation": np.nan,
                "hardness": np.nan,
                "impact": np.nan,
                "source": "s00170-025-16359-0_table2",
            }
        )
    return rows


def synthesize_mtml_rows(n_per_material: int = 24, seed: int = 20260801) -> list[dict[str, Any]]:
    """Resample within Sci Reports published target envelopes + paper print-parameter ranges."""
    rng = np.random.default_rng(seed)
    patterns = ("grid", "honeycomb")
    # Layer height mostly 0.4 mm in Sci Reports G-code; also include common FDM levels.
    layer_choices = (0.1, 0.2, 0.3, 0.4)
    rows: list[dict[str, Any]] = []

    for material in ("pla", "abs", "petg"):
        tstats = TENSILE_STATS[material]
        hi = HARDNESS_IMPACT[material]
        base = DEFAULT_PRINT[material]
        for i in range(n_per_material):
            # Infill was the primary varied process feature in Sci Reports (5–100%, hardness/impact often ≥60).
            if i < n_per_material // 3:
                infill = float(rng.uniform(5, 50))
            else:
                infill = float(rng.uniform(60, 100))

            # Mild positive coupling of strength-like targets with denser infill.
            strength_boost = (infill - 50.0) / 100.0  # ~-0.45 .. +0.5

            load_kn = _clip_quantile(rng, *tstats["load_at_peak_kn"])
            tensile = _clip_quantile(rng, *tstats["tensile_strength"]) * (1.0 + 0.08 * strength_boost)
            tensile = float(np.clip(tensile, tstats["tensile_strength"][0], tstats["tensile_strength"][4]))
            red = _clip_quantile(rng, *tstats["reduction_area"])
            elong = _clip_quantile(rng, *tstats["elongation"])
            hardness = _tri(rng, *hi["hardness"]) * (1.0 + 0.03 * strength_boost)
            impact = _tri(rng, *hi["impact"]) * (1.0 + 0.10 * strength_boost)
            impact = float(np.clip(impact, hi["impact"][0], hi["impact"][2]))

            # Small jitter around material-typical print settings within realistic FDM bounds.
            nozzle = base["nozzle_temperature"] + float(rng.uniform(-10, 10))
            bed = base["bed_temperature"] + float(rng.uniform(-5, 10))
            speed = base["print_speed"] + float(rng.choice([-20, -10, 0, 10, 25]))
            wall = float(rng.choice([1.0, 2.0, 3.0, 4.0]))
            fan = base["fan_speed"]
            if material == "petg":
                fan = float(rng.choice([30, 50, 70]))
            elif material == "pla":
                fan = float(rng.choice([80, 100]))

            rows.append(
                {
                    "material": material,
                    "layer_height": float(rng.choice(layer_choices)),
                    "wall_thickness": wall,
                    "infill_density": round(infill, 1),
                    "infill_pattern": patterns[int(rng.integers(0, 2))],
                    "print_speed": max(20.0, speed),
                    "nozzle_temperature": round(nozzle, 1),
                    "bed_temperature": round(max(40.0, bed), 1),
                    "fan_speed": fan,
                    "load_at_peak": round(load_kn * 1000.0, 1),  # kN → N
                    "tensile_strength": round(tensile, 2),
                    "reduction_area": round(red, 2),
                    "elongation": round(elong, 2),
                    "hardness": round(float(np.clip(hardness, 60, 90)), 2),
                    "impact": round(impact, 2),
                    "source": "synthetic_s41598_ranges",
                }
            )
    return rows


def build(n_synthetic_per_material: int = 40) -> pd.DataFrame:
    # Real rows (~79) + 40×3 synthetic ≈ 200 total.
    rows = []
    rows.extend(load_open_fdm_rows())
    rows.extend(load_ogunsanya_pla_rows())
    rows.extend(synthesize_mtml_rows(n_per_material=n_synthetic_per_material))
    df = pd.DataFrame(rows, columns=COLUMNS)
    # Canonical material casing
    df["material"] = df["material"].str.lower()
    df["infill_pattern"] = df["infill_pattern"].str.lower()
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT_CSV, index=False, quoting=csv.QUOTE_MINIMAL)
    return df


def main() -> None:
    df = build()
    print(f"Wrote {OUT_CSV} ({len(df)} rows)")
    print(df.groupby(df.material.str.lower()).size())
    print("NaN rates:")
    print(df.isna().mean().round(3))
    print("By source:")
    print(df.groupby("source").size())


if __name__ == "__main__":
    main()
