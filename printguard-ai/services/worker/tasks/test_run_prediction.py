import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[3]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from services.worker.tasks import run_prediction as run_prediction_module


def print_params(material: str) -> dict:
    return {
        "layer_height": 0.2,
        "wall_thickness": 2,
        "infill_density": 20,
        "infill_pattern": "grid",
        "nozzle_temperature": 210,
        "bed_temperature": 60,
        "print_speed": 50,
        "material": material,
        "fan_speed": 100,
    }


def test_petg_core_prediction_is_rejected_before_model_inference(tmp_path, monkeypatch):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")
    monkeypatch.setattr(
        run_prediction_module,
        "analyze_stl",
        lambda _file_path: {"source": "stl"},
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PETG")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(
        ValueError,
        match="PETG core risk prediction is not yet validated",
    ):
        run_prediction_module.run_prediction(
            str(model_path),
            print_params=print_params("petg"),
        )


@pytest.mark.parametrize(("material", "encoded"), [("abs", 0), ("pla", 1)])
def test_validated_core_materials_keep_existing_encoding(
    material,
    encoded,
    tmp_path,
    monkeypatch,
):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")
    observed = {}
    monkeypatch.setattr(
        run_prediction_module,
        "analyze_stl",
        lambda _file_path: {"source": "stl"},
    )

    def fake_predict(features, context):
        observed["material"] = features["material"]
        return {
            "risk_score": 25,
            "status": "Low Risk",
            "failure_analysis": [],
            "failure_types": [],
            "failure_categories": [],
            "features": features,
            "model": "baseline_xgboost",
        }

    monkeypatch.setattr(run_prediction_module, "predict", fake_predict)
    monkeypatch.setattr(
        run_prediction_module,
        "explain_prediction",
        lambda prediction, features: {
            "failure_reasons": [],
            "recommendations": [],
        },
    )

    run_prediction_module.run_prediction(
        str(model_path),
        print_params=print_params(material),
    )

    assert observed["material"] == encoded
