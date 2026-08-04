import sys
import json
from pathlib import Path

import joblib

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))


class ConstantPredictor:
    def __init__(self, value):
        self.value = value

    def predict(self, _features):
        return [self.value]


def test_risk_level_high_when_three_metrics_are_below_reference():
    from services.api.ml.summary import build_summary

    details = [
        {"metric": "tensile_strength", "value": 10.0, "status": "ok", "r2": 0.9},
        {"metric": "hardness", "value": 10.0, "status": "ok", "r2": 0.9},
        {"metric": "impact", "value": 1.0, "status": "ok", "r2": 0.9},
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}},
        "hardness": {"reference": {"low": 70, "high": 90}},
        "impact": {"reference": {"low": 10, "high": 30}},
    }

    summary = build_summary("pla", details, meta)

    assert summary["risk_level"] == "high"
    assert len(summary["risk_points"]) == 3
    assert summary["confidence"] == 0.9
    assert summary["evidence_quality"] == "limited"

def test_summary_marks_non_positive_r2_as_insufficient_evidence():
    from services.api.ml.summary import build_summary

    details = [
        {
            "metric": "tensile_strength",
            "value": 10.0,
            "status": "ok",
            "r2": -0.2,
            "model": "knn",
        },
        {
            "metric": "hardness",
            "value": 10.0,
            "status": "ok",
            "r2": 0.0,
            "model": "extra_trees",
        },
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}},
        "hardness": {"reference": {"low": 70, "high": 90}},
    }

    summary = build_summary("pla", details, meta)

    assert summary["confidence"] == 0.0
    assert summary["evidence_quality"] == "insufficient"


def test_summary_uses_clipped_r2_without_claiming_validated_accuracy():
    from services.api.ml.summary import build_summary

    details = [
        {
            "metric": "tensile_strength",
            "value": 55.0,
            "status": "ok",
            "r2": 0.8,
            "model": "knn",
        },
        {
            "metric": "hardness",
            "value": 80.0,
            "status": "ok",
            "r2": -0.2,
            "model": "extra_trees",
        },
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}},
        "hardness": {"reference": {"low": 70, "high": 90}},
    }

    summary = build_summary("pla", details, meta)

    assert summary["confidence"] == 0.4
    assert summary["evidence_quality"] == "limited"


def test_router_uses_custom_models_root_without_production_artifacts(tmp_path):
    from services.api.ml.router import ModelRouter

    (tmp_path / "pla" / "tensile_strength").mkdir(parents=True)
    (tmp_path / "pla" / "hardness").mkdir(parents=True)
    joblib.dump(
        ConstantPredictor(55.1234),
        tmp_path / "pla" / "tensile_strength" / "knn.joblib",
    )
    joblib.dump(
        ConstantPredictor(80.0),
        tmp_path / "pla" / "hardness" / "random_forest.joblib",
    )
    (tmp_path / "routing.json").write_text(
        json.dumps(
            {
                "pla": {
                    "tensile_strength": "knn",
                    "hardness": "extra_trees",
                }
            }
        )
    )
    (tmp_path / "metrics_meta.json").write_text(
        json.dumps(
            {
                "pla": {
                    "tensile_strength": {
                        "label": "Tensile Strength",
                        "unit": "MPa",
                        "r2": {"knn": 0.8},
                        "reference": {"low": 40, "high": 70},
                    },
                    "hardness": {
                        "label": "Hardness",
                        "unit": "Shore D",
                        "r2": {"random_forest": -0.2},
                        "reference": {"low": 70, "high": 90},
                    },
                }
            }
        )
    )

    router = ModelRouter(models_root=tmp_path)
    result = router.predict(
        "pla",
        {
            "layer_height": 0.2,
            "wall_thickness": 2.0,
            "infill_density": 20,
            "infill_pattern": "grid",
            "print_speed": 50,
            "nozzle_temperature": 210,
            "bed_temperature": 60,
            "fan_speed": 100,
        },
    )

    assert result.keys() == {"material", "summary", "details"}
    assert result["material"] == "pla"
    assert len(result["details"]) == 6
    assert all(
        set(detail)
        == {"metric", "label", "value", "unit", "status", "model", "r2"}
        for detail in result["details"]
    )
    details = {detail["metric"]: detail for detail in result["details"]}
    assert details["tensile_strength"]["model"] == "knn"
    assert details["tensile_strength"]["value"] == 55.123
    assert details["hardness"]["model"] == "random_forest"
    assert details["load_at_peak"]["status"] == "unavailable"
    assert result["summary"]["confidence"] == 0.4
    assert result["summary"]["evidence_quality"] == "limited"
