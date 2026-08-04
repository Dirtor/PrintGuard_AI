from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from services.api.ml.constants import (
    FEATURE_COLUMNS,
    METRIC_LABELS,
    METRIC_UNITS,
    METRICS,
    get_preferred_algo,
)
from services.api.ml.summary import build_summary

DEFAULT_MODELS_ROOT = Path(__file__).resolve().parents[3] / "storage" / "models"


class ModelRouter:
    def __init__(self, models_root: Path | None = None) -> None:
        self.root = Path(models_root or DEFAULT_MODELS_ROOT)
        self.routing = json.loads((self.root / "routing.json").read_text())
        self.meta = json.loads((self.root / "metrics_meta.json").read_text())

    def _feature_frame(self, print_params: dict) -> pd.DataFrame:
        pattern = str(print_params["infill_pattern"]).lower()
        row = {
            "layer_height": float(print_params["layer_height"]),
            "wall_thickness": float(print_params["wall_thickness"]),
            "infill_density": float(print_params["infill_density"]),
            "infill_pattern_grid": 1.0 if pattern == "grid" else 0.0,
            "infill_pattern_honeycomb": 1.0 if pattern == "honeycomb" else 0.0,
            "print_speed": float(print_params["print_speed"]),
            "nozzle_temperature": float(print_params["nozzle_temperature"]),
            "bed_temperature": float(print_params["bed_temperature"]),
            "fan_speed": float(print_params["fan_speed"]),
        }
        return pd.DataFrame([row])[FEATURE_COLUMNS]

    def _load(self, material: str, metric: str, algo: str):
        path = self.root / material / metric / f"{algo}.joblib"
        if not path.exists():
            return None
        return joblib.load(path)

    def predict(self, material: str, print_params: dict) -> dict:
        material = material.lower()
        features = self._feature_frame(print_params)
        details = []
        loaded_any = False

        for metric in METRICS:
            preferred = self.routing.get(material, {}).get(metric) or get_preferred_algo(material, metric)
            model = self._load(material, metric, preferred)
            used = preferred
            if model is None:
                model = self._load(material, metric, "random_forest")
                used = "random_forest"

            metric_meta = (self.meta.get(material) or {}).get(metric) or {}
            if model is None:
                details.append(
                    {
                        "metric": metric,
                        "label": METRIC_LABELS[metric],
                        "value": None,
                        "unit": METRIC_UNITS[metric],
                        "model": preferred,
                        "r2": None,
                        "status": "unavailable",
                    }
                )
                continue

            loaded_any = True
            value = float(model.predict(features)[0])
            if "real_validation_r2" in metric_meta:
                r2 = (metric_meta.get("real_validation_r2") or {}).get(used)
            else:
                r2 = (metric_meta.get("r2") or {}).get(used)
            promoted = bool((metric_meta.get("promoted") or {}).get(used, False))
            details.append(
                {
                    "metric": metric,
                    "label": metric_meta.get("label") or METRIC_LABELS[metric],
                    "value": round(value, 3),
                    "unit": metric_meta.get("unit") or METRIC_UNITS[metric],
                    "model": used,
                    "r2": r2,
                    "status": "ok" if promoted else "experimental",
                }
            )

        if not loaded_any:
            raise FileNotFoundError(
                "No mechanical models available; run scripts/train_mechanical_models.py"
            )
        summary = build_summary(material, details, self.meta.get(material) or {})
        return {"material": material, "summary": summary, "details": details}
