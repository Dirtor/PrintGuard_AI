#!/usr/bin/env python3
"""Evaluate ModelRouter on fixed splits (open-FDM holdout + SciRep defaults protocol)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from services.api.ml.infill_patterns import map_infill_pattern
from services.api.ml.router import ModelRouter
from services.api.ml.specimen import build_geometry_context
from services.ml.features.geometry import extract_geometry_features

ROOT = Path(__file__).resolve().parents[1]
SPLITS_PATH = ROOT / "data" / "datasets" / "eval_splits.json"
OUT_DIR = ROOT / "data" / "raw" / "external" / "stl_paired_candidates" / "results"


def _temps(defaults: dict, material: str) -> dict:
    return dict(defaults["temps_by_material"][material])


def eval_open_fdm_holdout(splits: dict, router: ModelRouter) -> dict:
    df = pd.read_csv(ROOT / splits["open_fdm_csv"])
    idxs = splits["open_fdm_holdout_indices"]
    errs_t, errs_e, rows = [], [], []
    for i in idxs:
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
        by = {
            d["metric"]: d["value"]
            for d in router.predict(params["material"], params)["details"]
            if d["status"] == "ok"
        }
        et = abs(by["tensile_strength"] - float(r["tension_strenght"]))
        ee = abs(by["elongation"] - float(r["elongation"]))
        errs_t.append(et)
        errs_e.append(ee)
        rows.append({"index": int(i), "material": params["material"], "abs_err_tensile": et})
    return {
        "n": len(errs_t),
        "tensile_MAE": round(float(np.mean(errs_t)), 3) if errs_t else None,
        "elong_MAE": round(float(np.mean(errs_e)), 3) if errs_e else None,
        "tensile_P90": round(float(np.percentile(errs_t, 90)), 3) if errs_t else None,
        "rows": rows,
    }


def eval_scirep(splits: dict, router: ModelRouter) -> dict:
    cfg = splits["scirep_2024_external"]
    defaults = cfg["defaults"]
    df = pd.read_csv(ROOT / cfg["csv"])
    errs, by_mat, rows = [], {"pla": [], "abs": [], "petg": []}, []
    for i, r in df.iterrows():
        mat = str(r["material"]).strip().lower()
        raw = str(r["infill_pattern_raw"]).strip().lower()
        mapped, unmapped = map_infill_pattern(raw)
        temps = _temps(defaults, mat)
        params = {
            "layer_height": float(defaults["layer_height"]),
            "wall_thickness": int(defaults["wall_thickness"]),
            "infill_density": int(round(float(r["infill_density"]))),
            "infill_pattern": mapped,
            "print_speed": int(defaults["print_speed"]),
            "material": mat,
            **temps,
        }
        by = {
            d["metric"]: d["value"]
            for d in router.predict(mat, params)["details"]
            if d["status"] == "ok"
        }
        err = abs(by["tensile_strength"] - float(r["tensile_strength_mpa"]))
        errs.append(err)
        by_mat[mat].append(err)
        rows.append(
            {
                "index": int(i),
                "material": mat,
                "infill_pattern_raw": raw,
                "infill_pattern": mapped,
                "pattern_unmapped": unmapped,
                "defaults_applied": True,
                "abs_err_tensile": err,
            }
        )
    return {
        "n": len(errs),
        "defaults_applied": True,
        "protocol": cfg["protocol"],
        "tensile_MAE": round(float(np.mean(errs)), 3),
        "tensile_P90": round(float(np.percentile(errs, 90)), 3),
        "mae_by_material": {k: round(float(np.mean(v)), 3) for k, v in by_mat.items() if v},
        "rows": rows,
    }


def eval_geometry_smoke(splits: dict) -> dict:
    out = {}
    for rel in splits["geometry_smoke_stls"]:
        path = ROOT / rel
        feats = extract_geometry_features(str(path))
        ctx = build_geometry_context(feats)
        out[rel] = {
            "triangle_count": feats["triangle_count"],
            "complexity": feats["complexity"],
            "extents_mm": feats["extents_mm"],
            "specimen_likeness": ctx["specimen_likeness"],
        }
    return out


def eval_mechanical_gt_stls(splits: dict, router: ModelRouter) -> dict:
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
    base = {
        d["metric"]: d["value"]
        for d in router.predict("pla", params)["details"]
        if d["status"] == "ok"
    }
    out = {
        "provisional": splits.get("mechanical_gt_stls_provisional", False),
        "params_only_tensile": base.get("tensile_strength"),
        "stls": {},
    }
    for rel in splits["mechanical_gt_stls"]:
        path = ROOT / rel
        if not path.exists():
            out["stls"][rel] = {"missing": True}
            continue
        feats = extract_geometry_features(str(path))
        ctx = build_geometry_context(feats)
        out["stls"][rel] = {
            "triangle_count": feats["triangle_count"],
            "extents_mm": feats["extents_mm"],
            "specimen_likeness": ctx["specimen_likeness"],
            "tensile_unchanged": base.get("tensile_strength"),
        }
    return out


def main() -> None:
    splits = json.loads(SPLITS_PATH.read_text())
    router = ModelRouter()
    summary = {
        "open_fdm_holdout": eval_open_fdm_holdout(splits, router),
        "scirep_2024": eval_scirep(splits, router),
        "geometry_smoke": eval_geometry_smoke(splits),
        "mechanical_gt_stls": eval_mechanical_gt_stls(splits, router),
    }
    # Drop bulky per-row dumps from console; keep in file.
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_path = OUT_DIR / "eval_splits_results.json"
    out_path.write_text(json.dumps(summary, indent=2))
    brief = {
        "open_fdm_holdout": {
            k: summary["open_fdm_holdout"][k]
            for k in ("n", "tensile_MAE", "elong_MAE", "tensile_P90")
        },
        "scirep_2024": {
            k: summary["scirep_2024"][k]
            for k in ("n", "tensile_MAE", "tensile_P90", "mae_by_material", "defaults_applied")
        },
        "geometry_smoke_likeness": {
            Path(k).name: v["specimen_likeness"]
            for k, v in summary["geometry_smoke"].items()
        },
        "mechanical_gt": summary["mechanical_gt_stls"],
    }
    print(json.dumps(brief, indent=2))
    print(f"wrote {out_path}")


if __name__ == "__main__":
    main()
