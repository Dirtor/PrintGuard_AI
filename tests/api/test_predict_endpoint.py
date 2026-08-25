from unittest.mock import patch

from services.api.app.schemas.print_params import PrintParams
from services.api.app.schemas.predict import MechanicalReport, PredictRequest, PredictResponse
from services.api.app.services.prediction_service import (
    attach_mechanical,
    attach_printability,
)


def test_print_params_material_includes_petg():
    field = PrintParams.__fields__["material"]
    assert "petg" in field.type_.__args__


def test_print_params_allows_wall_thickness_12():
    params = PrintParams(
        layer_height=0.2,
        wall_thickness=12,
        infill_density=20,
        infill_pattern="grid",
        nozzle_temperature=210,
        bed_temperature=60,
        print_speed=50,
        material="pla",
        fan_speed=100,
    )
    assert params.wall_thickness == 12


def test_predict_response_has_optional_mechanical():
    assert "mechanical" in PredictResponse.__fields__
    assert PredictResponse.__fields__["mechanical"].outer_type_ is MechanicalReport or (
        PredictResponse.__fields__["mechanical"].allow_none is True
    )


def test_predict_response_has_printability():
    assert "printability" in PredictResponse.__fields__
    assert "printer_context" in PredictRequest.__fields__


def test_attach_mechanical_keeps_nested_report_off_top_level():
    base = {
        "status": "High Risk",
        "risk_score": 90,
        "failure_types": ["Warping"],
        "failure_categories": ["thermal"],
        "failure_reasons": ["Existing reason"],
        "recommendations": ["Existing rec"],
        "features": {"layer_height": 0.2},
        "model": "baseline_xgboost",
    }
    report = {
        "material": "pla",
        "summary": {
            "confidence": 0.8,
            "risk_level": "medium",
            "risk_points": ["Tensile strength below typical PLA range"],
        },
        "details": [
            {
                "metric": "tensile_strength",
                "label": "Tensile Strength",
                "value": 20.0,
                "unit": "MPa",
                "model": "knn",
                "r2": 0.8,
                "status": "ok",
            }
        ],
    }
    with patch(
        "services.api.app.services.prediction_service.ModelRouter"
    ) as router_cls:
        router_cls.return_value.predict.return_value = report
        out = attach_mechanical(
            base,
            {
                "layer_height": 0.2,
                "wall_thickness": 2,
                "infill_density": 20,
                "infill_pattern": "grid",
                "print_speed": 50,
                "nozzle_temperature": 210,
                "bed_temperature": 60,
                "fan_speed": 100,
                "material": "pla",
            },
        )

    assert out["risk_score"] == 90
    assert out["status"] == "High Risk"
    assert out["failure_types"] == ["Warping"]
    assert out["failure_reasons"] == ["Existing reason"]
    assert out["recommendations"] == ["Existing rec"]
    # No STL extents → specimen_likeness=low → confidence scaled + extrapolation note
    assert out["mechanical"]["summary"]["confidence"] == 0.52
    assert out["geometry_context"]["specimen_likeness"] == "low"
    assert any("parameter-only extrapolation" in r for r in out["mechanical"]["summary"]["risk_points"])
    assert "Tensile strength below typical PLA range" in out["mechanical"]["summary"]["risk_points"]
    assert "mechanical-router-v1" in out["model"]
    assert out["mechanical"]["summary"]["risk_level"] == "medium"
    MechanicalReport.parse_obj(out["mechanical"])


def test_attach_mechanical_propagates_missing_models():
    with patch(
        "services.api.app.services.prediction_service.ModelRouter"
    ) as router_cls:
        router_cls.return_value.predict.side_effect = FileNotFoundError(
            "No mechanical models available; run scripts/train_mechanical_models.py"
        )
        try:
            attach_mechanical(
                {
                    "status": "Low Risk",
                    "risk_score": 20,
                    "failure_types": [],
                    "failure_reasons": [],
                    "recommendations": [],
                    "features": {},
                    "model": "baseline_xgboost",
                },
                {"material": "pla", "infill_pattern": "grid", "layer_height": 0.2,
                 "wall_thickness": 2, "infill_density": 20, "print_speed": 50,
                 "nozzle_temperature": 210, "bed_temperature": 60, "fan_speed": 100},
            )
            assert False, "expected FileNotFoundError"
        except FileNotFoundError as exc:
            assert "mechanical models" in str(exc)


def test_attach_printability_answers_four_questions():
    out = attach_printability(
        {
            "extracted_features": {
                "bbox_mm": [0, 0, 0, 20, 20, 20],
                "extents_mm": [20, 20, 20],
                "bed_contact_mm2": 400.0,
                "overhang_ratio": 0.0,
                "min_extent_mm": 20.0,
                "volume_reliable": True,
                "triangle_count": 12,
            },
            "recommendations": ["Existing rec"],
            "failure_reasons": ["Existing reason"],
        },
        {"material": "pla"},
        {
            "build_volume_x": 256,
            "build_volume_y": 256,
            "build_volume_z": 256,
            "supported_materials": ["pla"],
            "enclosure": False,
        },
    )
    report = out["printability"]
    assert report["verdict_label"] == "建议直接打印"
    assert report["success"]["likelihood_label"] == "文件级成功可能性较高"
    assert report["success"]["estimate_low"] == 80
    assert report["success"]["estimate_high"] == 90
    assert report["failure_reasons"] == []
    assert out["status"] == "Low Risk"
    assert out["risk_score"] == 25
    assert out["failure_types"] == []
    assert out["failure_categories"] == []
    assert out["failure_reasons"] == []
    assert out["recommendations"] == []


def test_printability_replaces_xgboost_failures_after_mechanical():
    base = {
        "status": "Low Risk",
        "risk_score": 9,
        "failure_types": ["Layer Shift", "Filament Grinding"],
        "failure_categories": ["Motion & Accuracy"],
        "failure_reasons": ["High print speed increases vibration and layer shift risk."],
        "recommendations": ["Lower print speed and ensure belts and frame are tight."],
        "features": {"layer_height": 0.2},
        "model": "baseline_xgboost",
        "extracted_features": {
            "bbox_mm": [0, 0, 0, 8, 8, 60],
            "extents_mm": [60, 8, 8],
            "bed_contact_mm2": 64.0,
            "overhang_ratio": 0.0,
            "min_extent_mm": 8.0,
            "volume_reliable": True,
            "triangle_count": 12,
        },
    }
    report = {
        "material": "pla",
        "summary": {
            "confidence": 0.8,
            "risk_level": "medium",
            "risk_points": ["Tensile strength below typical PLA range"],
        },
        "details": [],
    }
    with patch(
        "services.api.app.services.prediction_service.ModelRouter"
    ) as router_cls:
        router_cls.return_value.predict.return_value = report
        after_mech = attach_mechanical(
            base,
            {
                "layer_height": 0.2,
                "wall_thickness": 2,
                "infill_density": 20,
                "infill_pattern": "grid",
                "print_speed": 200,
                "nozzle_temperature": 210,
                "bed_temperature": 60,
                "fan_speed": 100,
                "material": "pla",
            },
        )
    out = attach_printability(
        after_mech,
        {"material": "pla"},
        {
            "build_volume_x": 256,
            "build_volume_y": 256,
            "build_volume_z": 256,
            "supported_materials": ["pla"],
            "enclosure": False,
        },
    )
    assert out["printability"]["verdict"] == "modify_then_print"
    assert out["status"] == "Medium Risk"
    assert out["risk_score"] == 55
    assert "Layer Shift" not in out["failure_types"]
    assert "Filament Grinding" not in out["failure_types"]
    assert "底部接触面积太小" in out["failure_types"]
    assert "底部接触面积太小" in out["failure_reasons"]
    assert "增加Brim" in out["recommendations"]
    assert out["mechanical"]["summary"]["risk_level"] == "medium"
