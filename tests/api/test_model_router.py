from services.api.ml.summary import build_summary


def test_risk_level_high_when_many_points():
    details = [
        {"metric": "tensile_strength", "value": 10.0, "status": "ok", "r2": 0.9, "model": "knn"},
        {"metric": "hardness", "value": 10.0, "status": "ok", "r2": 0.9, "model": "extra_trees"},
        {"metric": "impact", "value": 1.0, "status": "ok", "r2": 0.9, "model": "gradient_boosting"},
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}, "r2": {"knn": 0.9}},
        "hardness": {"reference": {"low": 70, "high": 90}, "r2": {"extra_trees": 0.9}},
        "impact": {"reference": {"low": 10, "high": 30}, "r2": {"gradient_boosting": 0.9}},
    }
    s = build_summary("pla", details, meta)
    assert s["risk_level"] == "high"
    assert 1 <= len(s["risk_points"]) <= 3
    assert s["confidence"] == 0.9


def test_confidence_floors_at_half_when_r2_non_positive():
    details = [
        {"metric": "tensile_strength", "value": 10.0, "status": "ok", "r2": -0.2, "model": "knn"},
        {"metric": "hardness", "value": 10.0, "status": "ok", "r2": -0.1, "model": "extra_trees"},
    ]
    meta = {
        "tensile_strength": {"reference": {"low": 40, "high": 70}},
        "hardness": {"reference": {"low": 70, "high": 90}},
    }
    s = build_summary("pla", details, meta)
    assert s["confidence"] == 0.5


def test_router_predicts_pla(tmp_path=None):
    from services.api.ml.router import ModelRouter

    r = ModelRouter()
    out = r.predict(
        "pla",
        {
            "layer_height": 0.2,
            "wall_thickness": 2,
            "infill_density": 20,
            "infill_pattern": "grid",
            "print_speed": 50,
            "nozzle_temperature": 210,
            "bed_temperature": 60,
            "fan_speed": 100,
        },
    )
    assert out["summary"]["risk_level"] in {"low", "medium", "high"}
    assert len(out["details"]) == 6
