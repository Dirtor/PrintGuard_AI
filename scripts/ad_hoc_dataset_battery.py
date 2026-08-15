#!/usr/bin/env python3
"""Ad-hoc external dataset battery for ModelRouter + geometry honesty.

Sources attempted / used (2026-08-08):
- APMonitor manufacturing.csv (fresh download from apmonitor.com)
- UAV PLA optimization validation (Saleem1975 via jsDelivr)
- SciRep 2024 Appendix B (repo)
- Open FDM holdout via eval_splits.json
- Ogunsanya excerpt rows in mechanical_properties.csv
- Geometry smoke on dogbone official + joanna + repo STLs

Blocked locally: zenodo.org / raw.githubusercontent.com DNS → 0.0.0.0;
Mendeley PETG factorial file list did not expose downloadable blobs.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from services.api.ml.infill_patterns import map_infill_pattern
from services.api.ml.router import ModelRouter
from services.api.ml.specimen import adjust_confidence, build_geometry_context
from services.api.app.services.prediction_service import attach_mechanical
from services.ml.features.geometry import extract_geometry_features

ROOT = Path(__file__).resolve().parents[1]
ADHOC = ROOT / "data" / "raw" / "external" / "ad_hoc_eval"
OUT = ADHOC / "results"
SPLITS = ROOT / "data" / "datasets" / "eval_splits.json"

TEMPS = {
    "pla": {"nozzle_temperature": 210, "bed_temperature": 60, "fan_speed": 100},
    "abs": {"nozzle_temperature": 240, "bed_temperature": 90, "fan_speed": 0},
    "petg": {"nozzle_temperature": 235, "bed_temperature": 80, "fan_speed": 50},
}


def _tensile(router: ModelRouter, material: str, params: dict) -> float:
    by = {
        d["metric"]: d["value"]
        for d in router.predict(material, params)["details"]
        if d["status"] == "ok"
    }
    return float(by["tensile_strength"])


def eval_apmonitor(router: ModelRouter) -> dict:
    path = ADHOC / "downloads" / "apmonitor_manufacturing.csv"
    df = pd.read_csv(path)
    # column in download is tension_strength (not tension_strenght)
    tens_col = "tension_strength" if "tension_strength" in df.columns else "tension_strenght"
    errs = []
    schema_clip = 0
    for _, r in df.iterrows():
        wall = int(round(float(r["wall_thickness"])))
        if wall > 12:
            schema_clip += 1
            wall = 12
        params = {
            "layer_height": float(r["layer_height"]),
            "wall_thickness": wall,
            "infill_density": int(r["infill_density"]),
            "infill_pattern": str(r["infill_pattern"]).strip().lower(),
            "nozzle_temperature": int(r["nozzle_temperature"]),
            "bed_temperature": int(r["bed_temperature"]),
            "print_speed": int(r["print_speed"]),
            "material": str(r["material"]).strip().lower(),
            "fan_speed": int(r["fan_speed"]),
        }
        pred = _tensile(router, params["material"], params)
        errs.append(abs(pred - float(r[tens_col])))
    return {
        "source": "apmonitor.com manufacturing.csv (fresh)",
        "n": len(errs),
        "tensile_MAE": round(float(np.mean(errs)), 3),
        "tensile_P90": round(float(np.percentile(errs, 90)), 3),
        "wall_clipped_to_12": schema_clip,
        "note": "Likely overlaps open_fdm training rows — optimistic",
    }


def eval_uav_pla(router: ModelRouter) -> dict:
    opt = pd.read_csv(ADHOC / "downloads" / "uav_optimal_settings.csv")
    val = pd.read_csv(ADHOC / "downloads" / "uav_validation_results.csv")
    kv = {str(r["item"]).strip().lower(): r["value"] for _, r in opt.iterrows()}
    # Map walls → wall_thickness mm proxy (count as integer thickness feature)
    params = {
        "layer_height": float(kv["layer height"]),
        "wall_thickness": int(round(float(kv["number of walls"]))),
        "infill_density": int(round(float(kv["infill percentage"]))),
        "infill_pattern": "grid",
        "print_speed": 50,
        "material": "pla",
        "bed_temperature": int(round(float(kv["build plate temperature"]))),
        "nozzle_temperature": 210,
        "fan_speed": 100,
    }
    pred = _tensile(router, "pla", params)
    actuals = val["actual_tensile_strength_mpa"].astype(float).tolist()
    mean_gt = float(np.mean(actuals))
    errs = [abs(pred - a) for a in actuals]
    return {
        "source": "Saleem1975/uav-3d-printing-optimization validation (jsDelivr)",
        "n_validation_prints": len(actuals),
        "params_mapped": params,
        "pred_tensile": pred,
        "gt_mean": round(mean_gt, 3),
        "gt_min": round(min(actuals), 3),
        "gt_max": round(max(actuals), 3),
        "abs_err_vs_mean_gt": round(abs(pred - mean_gt), 3),
        "mae_vs_each_print": round(float(np.mean(errs)), 3),
        "mapping_caveat": "number_of_walls→wall_thickness; nozzle/fan/speed defaults applied",
    }


def eval_scirep(router: ModelRouter) -> dict:
    splits = json.loads(SPLITS.read_text())
    cfg = splits["scirep_2024_external"]
    defaults = cfg["defaults"]
    df = pd.read_csv(ROOT / cfg["csv"])
    errs = []
    for _, r in df.iterrows():
        mat = str(r["material"]).strip().lower()
        mapped, _ = map_infill_pattern(str(r["infill_pattern_raw"]))
        params = {
            "layer_height": float(defaults["layer_height"]),
            "wall_thickness": int(defaults["wall_thickness"]),
            "infill_density": int(round(float(r["infill_density"]))),
            "infill_pattern": mapped,
            "print_speed": int(defaults["print_speed"]),
            "material": mat,
            **defaults["temps_by_material"][mat],
        }
        pred = _tensile(router, mat, params)
        errs.append(abs(pred - float(r["tensile_strength_mpa"])))
    return {
        "source": "SciRep 2024 Appendix B (repo extract)",
        "n": len(errs),
        "defaults_applied": True,
        "tensile_MAE": round(float(np.mean(errs)), 3),
        "tensile_P90": round(float(np.percentile(errs, 90)), 3),
    }


def eval_open_fdm_holdout(router: ModelRouter) -> dict:
    splits = json.loads(SPLITS.read_text())
    df = pd.read_csv(ROOT / splits["open_fdm_csv"])
    errs = []
    for i in splits["open_fdm_holdout_indices"]:
        r = df.iloc[i]
        params = {
            "layer_height": float(r["layer_height"]),
            "wall_thickness": int(min(12, max(1, round(float(r["wall_thickness"]))))),
            "infill_density": int(r["infill_density"]),
            "infill_pattern": str(r["infill_pattern"]).strip().lower(),
            "nozzle_temperature": int(r["nozzle_temperature"]),
            "bed_temperature": int(r["bed_temperature"]),
            "print_speed": int(r["print_speed"]),
            "material": str(r["material"]).strip().lower(),
            "fan_speed": int(r["fan_speed"]),
        }
        pred = _tensile(router, params["material"], params)
        errs.append(abs(pred - float(r["tension_strenght"])))
    return {
        "source": "open FDM holdout (eval_splits.json)",
        "n": len(errs),
        "tensile_MAE": round(float(np.mean(errs)), 3),
    }


def eval_ogunsanya(router: ModelRouter) -> dict:
    df = pd.read_csv(ROOT / "data/datasets/mechanical_properties.csv")
    sub = df[df["source"] == "s00170-025-16359-0_table2"].copy()
    errs = []
    for _, r in sub.iterrows():
        if pd.isna(r["tensile_strength"]):
            continue
        params = {
            "layer_height": float(r["layer_height"]),
            "wall_thickness": int(r["wall_thickness"]),
            "infill_density": int(r["infill_density"]),
            "infill_pattern": str(r["infill_pattern"]).strip().lower(),
            "print_speed": int(r["print_speed"]),
            "nozzle_temperature": int(r["nozzle_temperature"]),
            "bed_temperature": int(r["bed_temperature"]),
            "fan_speed": int(r["fan_speed"]),
            "material": str(r["material"]).strip().lower(),
        }
        pred = _tensile(router, params["material"], params)
        errs.append(abs(pred - float(r["tensile_strength"])))
    return {
        "source": "Ogunsanya IJAMT 2025 Table2 excerpt (in mechanical_properties.csv)",
        "n": len(errs),
        "tensile_MAE": round(float(np.mean(errs)), 3) if errs else None,
        "note": "Tiny n; may overlap training",
    }


def eval_geometry_and_confidence() -> dict:
    stls = {
        "official_dogbone": ROOT
        / "data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_official.stl",
        "approx_dogbone": ROOT
        / "data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_approx.stl",
        "joanna_towers": ROOT
        / "data/raw/external/stl_paired_candidates/samples/towers_v01.stl",
        "cube": ROOT / "data/test/samples/stl/cube_20mm.stl",
        "tall_tower": ROOT / "data/test/samples/stl/tall_tower.stl",
    }
    params = {
        "layer_height": 0.2,
        "wall_thickness": 2,
        "infill_density": 20,
        "infill_pattern": "grid",
        "nozzle_temperature": 210,
        "bed_temperature": 60,
        "print_speed": 50,
        "material": "pla",
        "fan_speed": 100,
    }
    router = ModelRouter()
    base_conf = router.predict("pla", params)["summary"]["confidence"]
    tensile_values = {}
    rows = {}
    for name, path in stls.items():
        feats = extract_geometry_features(str(path))
        ctx = build_geometry_context(feats)
        # Simulate attach_mechanical geometry path without xgboost
        fake = {
            "extracted_features": feats,
            "failure_reasons": [],
            "recommendations": [],
            "model": "noop",
            "failure_types": [],
            "failure_categories": [],
            "features": {},
        }
        out = attach_mechanical(fake, params)
        tensile = next(
            d["value"] for d in out["mechanical"]["details"] if d["metric"] == "tensile_strength"
        )
        tensile_values[name] = tensile
        rows[name] = {
            "triangle_count": feats["triangle_count"],
            "extents_mm": feats["extents_mm"],
            "specimen_likeness": ctx["specimen_likeness"],
            "confidence": out["mechanical"]["summary"]["confidence"],
            "base_confidence_before_geom": base_conf,
            "adjusted_confidence": adjust_confidence(base_conf, ctx["specimen_likeness"]),
            "tensile": tensile,
            "has_extrapolation_point": any(
                "parameter-only extrapolation" in p
                for p in out["mechanical"]["summary"]["risk_points"]
            ),
        }
    return {
        "tensile_identical_across_stls": len(set(tensile_values.values())) == 1,
        "tensile_by_stl": tensile_values,
        "stls": rows,
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    router = ModelRouter()
    report = {
        "network_limits": {
            "zenodo.org": "DNS 0.0.0.0",
            "raw.githubusercontent.com": "DNS 0.0.0.0",
            "mendeley_zvt28hz3kf": "page loads; file blobs not exposed to curl",
            "worked": ["apmonitor.com", "cdn.jsdelivr.net (GitHub mirror)", "data.mendeley.com HTML"],
        },
        "mechanical": {
            "apmonitor_fresh": eval_apmonitor(router),
            "uav_pla_validation": eval_uav_pla(router),
            "open_fdm_holdout": eval_open_fdm_holdout(router),
            "scirep_2024": eval_scirep(router),
            "ogunsanya_excerpt": eval_ogunsanya(router),
        },
        "geometry_confidence": eval_geometry_and_confidence(),
    }
    out_path = OUT / "ad_hoc_battery.json"
    out_path.write_text(json.dumps(report, indent=2))
    brief = {
        "mechanical_MAE": {
            k: {
                kk: vv
                for kk, vv in v.items()
                if kk
                in {
                    "n",
                    "tensile_MAE",
                    "mae_vs_each_print",
                    "abs_err_vs_mean_gt",
                    "pred_tensile",
                    "gt_mean",
                    "n_validation_prints",
                }
            }
            for k, v in report["mechanical"].items()
        },
        "geometry": {
            "tensile_identical": report["geometry_confidence"]["tensile_identical_across_stls"],
            "likeness": {
                k: v["specimen_likeness"]
                for k, v in report["geometry_confidence"]["stls"].items()
            },
            "confidence": {
                k: v["confidence"] for k, v in report["geometry_confidence"]["stls"].items()
            },
        },
    }
    print(json.dumps(brief, indent=2))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
