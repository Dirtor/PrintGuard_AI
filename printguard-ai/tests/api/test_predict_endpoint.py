import sys
from pathlib import Path

import pytest


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


from services.api.app.api import routes_predict
from services.api.app.schemas.predict import PredictRequest, PredictResponse
from services.api.app.schemas.print_params import PrintParams
from services.api.app.services import prediction_service


def print_params(material: str = "pla") -> dict:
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


def core_result() -> dict:
    return {
        "status": "completed",
        "risk_score": 42,
        "failure_types": ["warping"],
        "failure_categories": ["adhesion"],
        "failure_analysis": [],
        "failure_reasons": ["Base reason"],
        "recommendations": ["Base recommendation"],
        "features": {"layer_height": 0.2},
        "model": "failure-risk-v1",
    }


def mechanical_result() -> dict:
    return {
        "material": "pla",
        "summary": {
            "confidence": 0.72,
            "evidence_quality": "limited",
            "risk_level": "medium",
            "risk_points": ["Tensile Strength below typical PLA range"],
        },
        "details": [
            {
                "metric": "tensile_strength",
                "label": "Tensile Strength",
                "value": 36.5,
                "unit": "MPa",
                "model": "knn",
                "r2": 0.72,
                "status": "ok",
            },
            {
                "metric": "hardness",
                "label": "Hardness",
                "value": 75.0,
                "unit": "Shore D",
                "model": "random_forest",
                "r2": -0.1,
                "status": "experimental",
            },
            {
                "metric": "impact",
                "label": "Impact Strength",
                "value": None,
                "unit": "kJ/m2",
                "model": "random_forest",
                "r2": None,
                "status": "unavailable",
            },
        ],
    }


class StaticRouter:
    def __init__(self, report: dict) -> None:
        self.report = report
        self.calls = []

    def predict(self, material: str, params: dict) -> dict:
        self.calls.append((material, params))
        return self.report


def test_print_params_accepts_petg():
    params = PrintParams(**print_params("petg"))

    assert params.material == "petg"


def test_predict_route_rejects_petg_before_core_model_inference(tmp_path, monkeypatch):
    model_path = tmp_path / "model.stl"
    model_path.write_text("placeholder")
    monkeypatch.setattr(prediction_service, "STORAGE_ROOT", tmp_path)
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-PETG")
    monkeypatch.setattr(
        "services.worker.tasks.run_prediction.analyze_stl",
        lambda _file_path: {"source": "stl"},
    )

    def fail_if_called(*args, **kwargs):
        raise AssertionError("core model inference must not run for PETG")

    monkeypatch.setattr("services.worker.tasks.run_prediction.predict", fail_if_called)

    with pytest.raises(routes_predict.HTTPException) as exc_info:
        routes_predict.predict(
            PredictRequest(file_path=str(model_path), print_params=print_params("petg"))
        )

    assert exc_info.value.status_code == 400
    assert exc_info.value.detail == "PETG core risk prediction is not yet validated"
    assert routes_predict.job_store.get("JOB-PETG")["status"] == "failed"


def test_predict_response_allows_mechanical_report_to_be_omitted():
    response = PredictResponse(job_id="JOB-123", **core_result())

    assert response.mechanical is None


def test_predict_response_accepts_experimental_mechanical_report():
    response = PredictResponse(
        job_id="JOB-123",
        **core_result(),
        mechanical={"experimental": True, **mechanical_result()},
    )

    assert response.mechanical is not None
    assert response.mechanical.experimental is True
    assert [detail.status for detail in response.mechanical.details] == [
        "ok",
        "experimental",
        "unavailable",
    ]


def test_attach_mechanical_preserves_core_prediction_fields():
    result = core_result()
    original = {key: result[key] for key in result}
    params = print_params()
    router = StaticRouter(mechanical_result())

    attached = prediction_service.attach_mechanical(result, params, router=router)

    for field in (
        "risk_score",
        "status",
        "failure_types",
        "failure_categories",
        "failure_reasons",
        "recommendations",
        "model",
    ):
        assert attached[field] == original[field]
    assert attached["failure_reasons"] == ["Base reason"]
    assert attached["recommendations"] == ["Base recommendation"]
    assert attached["mechanical"] == {"experimental": True, **mechanical_result()}
    assert router.calls == [("pla", params)]


def test_attach_mechanical_degrades_only_missing_models():
    class MissingRouter:
        def predict(self, material: str, params: dict) -> dict:
            raise FileNotFoundError("models are not installed")

    result = core_result()

    attached = prediction_service.attach_mechanical(
        result,
        print_params(),
        router=MissingRouter(),
    )

    assert attached == {**result, "mechanical": None}


def test_attach_mechanical_propagates_unexpected_errors():
    class BrokenRouter:
        def predict(self, material: str, params: dict) -> dict:
            raise RuntimeError("bad model data")

    with pytest.raises(RuntimeError, match="bad model data"):
        prediction_service.attach_mechanical(
            core_result(),
            print_params(),
            router=BrokenRouter(),
        )


def test_execute_prediction_attaches_mechanical_after_core_prediction(monkeypatch):
    params = print_params()
    router = StaticRouter(mechanical_result())
    core = {**core_result(), "effective_print_params": params}
    monkeypatch.setattr(
        prediction_service,
        "resolve_storage_path",
        lambda _file_path: Path("/tmp/model.stl"),
    )
    monkeypatch.setattr(
        prediction_service,
        "run_prediction",
        lambda file_path, job_id, print_params: core,
    )

    result = prediction_service.execute_prediction(
        "storage/uploads/model.stl",
        job_id="JOB-123",
        print_params=params,
        router=router,
    )

    assert result["mechanical"] == {"experimental": True, **mechanical_result()}
    assert result["risk_score"] == 42


def test_execute_prediction_skips_mechanics_without_print_params(monkeypatch):
    core = core_result()
    monkeypatch.setattr(
        prediction_service,
        "resolve_storage_path",
        lambda _file_path: Path("/tmp/model.stl"),
    )
    monkeypatch.setattr(
        prediction_service,
        "run_prediction",
        lambda file_path, job_id, print_params: core,
    )

    def fail_if_constructed():
        raise AssertionError("mechanical router must not be constructed")

    monkeypatch.setattr(prediction_service, "ModelRouter", fail_if_constructed)

    result = prediction_service.execute_prediction("storage/uploads/model.stl")

    assert result == {**core, "mechanical": None}


def test_predict_route_returns_attached_mechanical_report(monkeypatch):
    attached = {**core_result(), "mechanical": {"experimental": True, **mechanical_result()}}
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-123")
    monkeypatch.setattr(routes_predict, "execute_prediction", lambda *args, **kwargs: attached)

    response = routes_predict.predict(
        PredictRequest(file_path="storage/uploads/model.stl", print_params=print_params())
    )

    assert response.mechanical is not None
    assert response.mechanical.experimental is True


def test_predict_route_omits_invalid_optional_mechanics_before_persisting(monkeypatch):
    report = {"experimental": True, **mechanical_result()}
    report["details"][0]["r2"] = "not-a-number"
    raw_result = {**core_result(), "mechanical": report}
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-BAD-MECHANICS")
    monkeypatch.setattr(
        routes_predict,
        "execute_prediction",
        lambda *args, **kwargs: raw_result,
    )

    response = routes_predict.predict(
        PredictRequest(file_path="storage/uploads/model.stl", print_params=print_params())
    )
    stored = routes_predict.job_store.get("JOB-BAD-MECHANICS")

    assert response.mechanical is None
    assert stored["status"] == "completed"
    assert stored["result"] == response.dict()


def test_predict_route_fails_job_before_persisting_invalid_core_response(monkeypatch):
    raw_result = {**core_result(), "risk_score": "not-a-number", "mechanical": None}
    monkeypatch.setattr(routes_predict, "create_job_id", lambda: "JOB-BAD-CORE")
    monkeypatch.setattr(
        routes_predict,
        "execute_prediction",
        lambda *args, **kwargs: raw_result,
    )

    with pytest.raises(routes_predict.HTTPException) as exc_info:
        routes_predict.predict(
            PredictRequest(file_path="storage/uploads/model.stl", print_params=print_params())
        )

    stored = routes_predict.job_store.get("JOB-BAD-CORE")
    assert exc_info.value.status_code == 500
    assert stored["status"] == "failed"
    assert stored["result"] is None
