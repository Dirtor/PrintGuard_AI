import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from services.api.app.api import routes_predict
from services.api.app.schemas.predict import PredictRequest
from services.api.app.services import prediction_service
from services.ml.features.common import encode_infill_pattern, encode_material
from services.ml.features.gcode import extract_gcode_features
from services.worker.tasks import run_prediction as run_prediction_module


def complete_print_params(material: str = "pla") -> dict:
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


def stub_inference(monkeypatch) -> None:
    monkeypatch.setattr(
        run_prediction_module,
        "predict",
        lambda features, context: {
            "risk_score": 25,
            "status": "Low Risk",
            "failure_analysis": [],
            "failure_types": [],
            "failure_categories": [],
            "features": features,
            "model": "baseline_xgboost",
        },
    )
    monkeypatch.setattr(
        run_prediction_module,
        "explain_prediction",
        lambda prediction, features: {
            "failure_reasons": [],
            "recommendations": [],
        },
    )


def api_result(parameter_source: str, defaulted_parameters: list[str]) -> dict:
    return {
        "status": "completed",
        "risk_score": 25,
        "failure_types": [],
        "failure_categories": [],
        "failure_analysis": [],
        "failure_reasons": [],
        "recommendations": [],
        "features": {"layer_height": 20.0},
        "model": "baseline_xgboost",
        "mechanical": None,
        "parameter_source": parameter_source,
        "defaulted_parameters": defaulted_parameters,
        "effective_print_params": {
            "layer_height": 0.2,
            "wall_thickness": 2,
            "infill_density": 79,
            "infill_pattern": "grid",
            "nozzle_temperature": 220,
            "bed_temperature": 65,
            "print_speed": 40,
            "material": "abs",
            "fan_speed": 25,
        },
    }


def test_predict_request_allows_gcode_without_print_params():
    request = PredictRequest(file_path="storage/uploads/model.gcode")

    assert request.print_params is None


def test_predict_request_accepts_partial_gcode_overrides():
    request = PredictRequest(
        file_path="storage/uploads/model.gcode",
        print_params={"wall_thickness": 0.8, "nozzle_temperature": 215},
    )

    assert request.print_params is not None
    assert request.print_params.to_feature_dict() == {
        "wall_thickness": 0.8,
        "nozzle_temperature": 215,
    }


def test_stl_without_print_params_is_rejected_clearly(tmp_path):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")

    with pytest.raises(
        ValueError,
        match="STL prediction requires print parameters or a slicer profile",
    ):
        run_prediction_module.run_prediction(str(model_path))


def test_predict_route_returns_400_for_stl_without_print_params(
    tmp_path,
    monkeypatch,
):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")
    monkeypatch.setattr(prediction_service, "STORAGE_ROOT", tmp_path)
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-STL-NO-PARAMS")

    with pytest.raises(routes_predict.HTTPException) as exc_info:
        routes_predict.predict(PredictRequest(file_path=str(model_path)))

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "STL prediction requires print parameters or a slicer profile"
    )
    assert routes_predict.job_store.get("JOB-STL-NO-PARAMS")["status"] == "failed"


def test_predict_route_returns_400_with_missing_fields_for_partial_stl(
    tmp_path,
    monkeypatch,
):
    model_path = tmp_path / "partial.stl"
    model_path.write_text("placeholder")
    monkeypatch.setattr(prediction_service, "STORAGE_ROOT", tmp_path)
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-STL-PARTIAL")

    with pytest.raises(routes_predict.HTTPException) as exc_info:
        routes_predict.predict(
            PredictRequest(
                file_path=str(model_path),
                print_params={"material": "pla"},
            )
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "STL prediction requires complete print parameters or a slicer profile; "
        "missing: layer_height, wall_thickness, infill_density, infill_pattern, "
        "nozzle_temperature, bed_temperature, print_speed, fan_speed"
    )
    assert routes_predict.job_store.get("JOB-STL-PARTIAL")["status"] == "failed"


def test_gcode_without_manual_params_uses_file_values_and_reports_defaults(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "auto.gcode"
    gcode_path.write_text(
        "; layer_height = 0.24\n"
        "; wall_thickness = 0.8\n"
        "; nozzle_temperature = 205\n"
        "; filament_type = PLA\n"
    )
    stub_inference(monkeypatch)

    result = run_prediction_module.run_prediction(str(gcode_path))

    assert result["parameter_source"] == "gcode+defaults"
    assert result["defaulted_parameters"] == [
        "infill_density",
        "infill_pattern",
        "bed_temperature",
        "print_speed",
        "fan_speed",
    ]
    assert result["features"]["layer_height"] == 24.0
    assert result["features"]["wall_thickness"] == 0.8
    assert result["features"]["nozzle_temperature"] == 205
    assert result["features"]["material"] == 1
    assert result["print_params"] is None
    assert result["effective_print_params"] == {
        "layer_height": 0.24,
        "wall_thickness": 0.8,
        "infill_density": 79,
        "infill_pattern": "grid",
        "nozzle_temperature": 205,
        "bed_temperature": 65,
        "print_speed": 40,
        "material": "pla",
        "fan_speed": 25,
    }
    assert "user_print_params" not in result


def test_gcode_user_params_override_file_values_and_report_remaining_defaults(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "override.gcode"
    gcode_path.write_text(
        "; layer_height = 0.28\n"
        "; nozzle_temperature = 205\n"
        "; filament_type = ABS\n"
    )
    stub_inference(monkeypatch)
    overrides = {"nozzle_temperature": 215, "material": "pla"}

    result = run_prediction_module.run_prediction(
        str(gcode_path),
        print_params=overrides,
    )

    assert result["parameter_source"] == "gcode+user_overrides"
    assert result["features"]["layer_height"] == pytest.approx(28.0)
    assert result["features"]["nozzle_temperature"] == 215
    assert result["features"]["material"] == 1
    assert result["defaulted_parameters"] == [
        "wall_thickness",
        "infill_density",
        "infill_pattern",
        "bed_temperature",
        "print_speed",
        "fan_speed",
    ]
    assert result["print_params"] == overrides
    assert result["effective_print_params"] == {
        "layer_height": 0.28,
        "wall_thickness": 2,
        "infill_density": 79,
        "infill_pattern": "grid",
        "nozzle_temperature": 215,
        "bed_temperature": 65,
        "print_speed": 40,
        "material": "pla",
        "fan_speed": 25,
    }
    assert "user_print_params" not in result


def test_partial_gcode_override_attaches_mechanics_with_complete_effective_params(
    monkeypatch,
):
    effective = complete_print_params()
    effective["nozzle_temperature"] = 215
    core = api_result("gcode+user_overrides", [])
    core["effective_print_params"] = effective
    partial = {"nozzle_temperature": 215}

    class RecordingRouter:
        def __init__(self):
            self.calls = []

        def predict(self, material, params):
            self.calls.append((material, params))
            return {}

    router = RecordingRouter()
    monkeypatch.setattr(
        prediction_service,
        "resolve_storage_path",
        lambda _file_path: Path("/tmp/model.gcode"),
    )
    monkeypatch.setattr(
        prediction_service,
        "run_prediction",
        lambda file_path, job_id, print_params: core,
    )

    result = prediction_service.execute_prediction(
        "storage/uploads/model.gcode",
        print_params=partial,
        router=router,
    )

    assert router.calls == [("pla", effective)]
    assert result["mechanical"] == {"experimental": True}


def test_stl_with_print_params_reports_user_source(tmp_path, monkeypatch):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")
    monkeypatch.setattr(
        run_prediction_module,
        "analyze_stl",
        lambda _file_path: {"source": "stl", "triangle_count": 12},
    )
    stub_inference(monkeypatch)
    params = complete_print_params()

    result = run_prediction_module.run_prediction(
        str(model_path),
        print_params=params,
    )

    assert result["parameter_source"] == "user"
    assert result["defaulted_parameters"] == []
    assert result["print_params"] == params
    assert result["effective_print_params"] == params
    assert "user_print_params" not in result


def test_gcode_petg_is_rejected_before_core_model_inference(tmp_path, monkeypatch):
    gcode_path = tmp_path / "petg.gcode"
    gcode_path.write_text("; filament_type = PETG\n")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PETG")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(
        ValueError,
        match="PETG core risk prediction is not yet validated",
    ):
        run_prediction_module.run_prediction(str(gcode_path))


def test_gcode_user_petg_override_is_rejected_before_core_model_inference(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "petg-override.gcode"
    gcode_path.write_text("; filament_type = PLA\n")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PETG")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(
        ValueError,
        match="PETG core risk prediction is not yet validated",
    ):
        run_prediction_module.run_prediction(
            str(gcode_path),
            print_params={"material": "petg"},
        )


def test_gcode_unsupported_material_is_rejected_before_core_model_inference(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "tpu.gcode"
    gcode_path.write_text("; filament_type = TPU\n")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for TPU")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(
        ValueError,
        match="Unsupported material for core risk prediction: tpu",
    ):
        run_prediction_module.run_prediction(str(gcode_path))


def test_gcode_material_variant_does_not_alias_to_supported_prefix(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "pla-plus.gcode"
    gcode_path.write_text("; filament_type = PLA+\n")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PLA+")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(ValueError) as exc_info:
        run_prediction_module.run_prediction(str(gcode_path))

    assert str(exc_info.value) == (
        "Unsupported material for core risk prediction: pla+"
    )


def test_gcode_material_value_with_spaces_is_rejected_in_full(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "pla-plus-words.gcode"
    gcode_path.write_text("; filament_type = PLA Plus\n")

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PLA Plus")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(ValueError) as exc_info:
        run_prediction_module.run_prediction(str(gcode_path))

    assert str(exc_info.value) == (
        "Unsupported material for core risk prediction: pla plus"
    )


def test_gcode_unsupported_infill_pattern_is_rejected_before_inference(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "gyroid.gcode"
    gcode_path.write_text(
        "; filament_type = PLA\n"
        "; infill_pattern = gyroid\n"
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for gyroid")

    monkeypatch.setattr(run_prediction_module, "predict", fail_if_called)

    with pytest.raises(ValueError) as exc_info:
        run_prediction_module.run_prediction(str(gcode_path))

    assert str(exc_info.value) == (
        "Unsupported infill pattern for core risk prediction: gyroid"
    )


def test_predict_route_returns_400_for_unsupported_material_override(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "asa.gcode"
    gcode_path.write_text("; filament_type = PLA\n")
    monkeypatch.setattr(prediction_service, "STORAGE_ROOT", tmp_path)
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-ASA")

    with pytest.raises(routes_predict.HTTPException) as exc_info:
        routes_predict.predict(
            PredictRequest(
                file_path=str(gcode_path),
                print_params={"material": "asa"},
            )
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == (
        "Unsupported material for core risk prediction: asa"
    )
    assert routes_predict.job_store.get("JOB-ASA")["status"] == "failed"


def test_gcode_parser_uses_decimal_walls_and_extrusion_feedrate(tmp_path):
    gcode_path = tmp_path / "realistic.gcode"
    gcode_path.write_text(
        "; wall_thickness = 0.8\n"
        "G0 X100 Y100 F9000\n"
        "G1 X110 Y110 F7200\n"
        "G1 E-1.0 F6000\n"
        "G1 X111 Y111 E0.5 F1800\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["wall_thickness"] == 0.8
    assert parsed["print_speed"] == 30


def test_gcode_parser_ignores_absolute_retractions_and_recovery_moves(tmp_path):
    gcode_path = tmp_path / "absolute-extrusion.gcode"
    gcode_path.write_text(
        "M82\n"
        "G1 X1 E100 F1800\n"
        "G1 E99 F6000\n"
        "G1 E100 F6000\n"
        "G1 X2 E99 F6000\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["print_speed"] == 30


def test_gcode_parser_tracks_relative_extrusion_deltas(tmp_path):
    gcode_path = tmp_path / "relative-extrusion.gcode"
    gcode_path.write_text(
        "M83\n"
        "G1 X1 E1 F1800\n"
        "G1 X2 E-1 F6000\n"
        "G1 E1 F6000\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["print_speed"] == 30


def test_gcode_parser_applies_g92_extrusion_resets(tmp_path):
    gcode_path = tmp_path / "reset-extrusion.gcode"
    gcode_path.write_text(
        "M82\n"
        "G1 X1 E100 F1200\n"
        "G92 E0\n"
        "G1 X2 E1 F1800\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["print_speed"] == 30


def test_gcode_parser_prefers_valid_print_speed_metadata(tmp_path):
    gcode_path = tmp_path / "metadata-speed.gcode"
    gcode_path.write_text(
        "; print_speed = 45\n"
        "G1 X111 Y111 E0.5 F1800\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["print_speed"] == 45


def test_gcode_parser_uses_final_print_temperature_after_warmup(tmp_path):
    gcode_path = tmp_path / "warmup-then-print.gcode"
    gcode_path.write_text(
        "M104 S150\n"
        "M140 S45\n"
        "M109 S210\n"
        "M190 S60\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["nozzle_temperature"] == 210
    assert parsed["bed_temperature"] == 60


def test_gcode_parser_ignores_shutdown_temperatures_after_printing_starts(tmp_path):
    gcode_path = tmp_path / "warmup-print-shutdown.gcode"
    gcode_path.write_text(
        "M104 S150\n"
        "M140 S45\n"
        "M109 S210\n"
        "M190 S60\n"
        "G1 X1 Y1 E1 F1800\n"
        "M104 S0\n"
        "M140 S0\n"
    )

    parsed = extract_gcode_features(str(gcode_path))

    assert parsed["nozzle_temperature"] == 210
    assert parsed["bed_temperature"] == 60


def test_prefixed_gcode_metadata_keys_are_ignored_and_defaulted(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "prefixed-keys.gcode"
    gcode_path.write_text(
        "; first_layer_height = 0.3\n"
        "; first_layer_bed_temperature = 90\n"
        "; filament_type = PLA\n"
    )
    stub_inference(monkeypatch)

    result = run_prediction_module.run_prediction(str(gcode_path))

    assert "layer_height" not in result["extracted_features"]
    assert "bed_temperature" not in result["extracted_features"]
    assert "layer_height" in result["defaulted_parameters"]
    assert "bed_temperature" in result["defaulted_parameters"]
    assert result["effective_print_params"]["layer_height"] == 0.2
    assert result["effective_print_params"]["bed_temperature"] == 65


@pytest.mark.parametrize(
    ("value", "encoded"),
    [("abs", 0), ("pla", 1), (0, 0), (1, 1)],
)
def test_material_encoder_preserves_supported_values(value, encoded):
    assert encode_material(value) == encoded


@pytest.mark.parametrize(
    ("value", "encoded"),
    [("grid", 0), ("honeycomb", 1), (0, 0), (1, 1)],
)
def test_infill_encoder_preserves_supported_values(value, encoded):
    assert encode_infill_pattern(value) == encoded


def test_material_encoder_rejects_unknown_values():
    with pytest.raises(ValueError, match="Unsupported material value: tpu"):
        encode_material("tpu")


def test_infill_encoder_rejects_unknown_values():
    with pytest.raises(ValueError, match="Unsupported infill pattern value: gyroid"):
        encode_infill_pattern("gyroid")


def test_invalid_gcode_numeric_metadata_is_ignored_and_defaulted(
    tmp_path,
    monkeypatch,
):
    gcode_path = tmp_path / "invalid-metadata.gcode"
    gcode_path.write_text(
        "; layer_height = 4.0\n"
        "; wall_thickness = 0\n"
        "; infill_density = 101\n"
        "; nozzle_temperature = 999\n"
        "; bed_temperature = 200\n"
        "; print_speed = 0\n"
        "; fan_speed = 150\n"
        "; filament_type = PLA\n"
    )
    stub_inference(monkeypatch)

    result = run_prediction_module.run_prediction(str(gcode_path))

    for name in (
        "layer_height",
        "wall_thickness",
        "infill_density",
        "nozzle_temperature",
        "bed_temperature",
        "print_speed",
        "fan_speed",
    ):
        assert name not in result["extracted_features"]
        assert name in result["defaulted_parameters"]
    assert result["effective_print_params"]["layer_height"] == 0.2
    assert result["effective_print_params"]["wall_thickness"] == 2
    assert result["effective_print_params"]["nozzle_temperature"] == 220


def test_predict_route_passes_none_and_persists_parameter_provenance(monkeypatch):
    observed = {}
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-AUTO-GCODE")

    def fake_execute(file_path, job_id, print_params):
        observed.update(
            file_path=file_path,
            job_id=job_id,
            print_params=print_params,
        )
        return api_result(
            "gcode+defaults",
            ["wall_thickness", "material"],
        )

    monkeypatch.setattr(routes_predict, "execute_prediction", fake_execute)

    response = routes_predict.predict(
        PredictRequest(file_path="storage/uploads/model.gcode")
    )
    stored = routes_predict.job_store.get("JOB-AUTO-GCODE")

    assert observed == {
        "file_path": "storage/uploads/model.gcode",
        "job_id": "JOB-AUTO-GCODE",
        "print_params": None,
    }
    assert response.parameter_source == "gcode+defaults"
    assert response.defaulted_parameters == ["wall_thickness", "material"]
    assert response.effective_print_params["layer_height"] == 0.2
    assert response.effective_print_params["material"] == "abs"
    assert stored["result"] == response.dict()
    assert stored["result"]["parameter_source"] == "gcode+defaults"
    assert stored["result"]["defaulted_parameters"] == [
        "wall_thickness",
        "material",
    ]
    assert stored["result"]["effective_print_params"] == (
        response.effective_print_params
    )


def test_gcode_auto_mode_does_not_construct_mechanical_router(monkeypatch):
    core = api_result("gcode+defaults", ["wall_thickness"])
    monkeypatch.setattr(
        prediction_service,
        "resolve_storage_path",
        lambda _file_path: Path("/tmp/model.gcode"),
    )
    monkeypatch.setattr(
        prediction_service,
        "run_prediction",
        lambda file_path, job_id, print_params: core,
    )

    def fail_if_constructed():
        raise AssertionError("mechanical router must not run for G-code auto mode")

    monkeypatch.setattr(prediction_service, "ModelRouter", fail_if_constructed)

    result = prediction_service.execute_prediction(
        "storage/uploads/model.gcode",
        print_params=None,
    )

    assert result == {**core, "mechanical": None}
