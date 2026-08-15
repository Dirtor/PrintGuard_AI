"""Tests for specimen likeness heuristic."""

from services.api.ml.specimen import (
    EXTRAPOLATION_RISK_POINT,
    adjust_confidence,
    build_geometry_context,
    classify_specimen_likeness,
)


def test_cube_extents_are_low_likeness():
    assert classify_specimen_likeness([20.0, 20.0, 20.0], 1.0) == "low"


def test_dogbone_envelope_is_high():
    assert classify_specimen_likeness([115.0, 19.0, 3.2], 115.0 / 19.0) == "high"


def test_long_part_medium():
    assert classify_specimen_likeness([80.0, 20.0, 20.0], 4.0) == "medium"


def test_confidence_scaled_for_low_likeness():
    assert adjust_confidence(0.8, "low") == 0.52
    assert adjust_confidence(0.5, "high") == 0.5


def test_geometry_context_from_features():
    ctx = build_geometry_context(
        {"extents_mm": [20.0, 20.0, 20.0], "aspect_ratio": 1.0, "triangle_count": 4}
    )
    assert ctx["specimen_likeness"] == "low"
    assert EXTRAPOLATION_RISK_POINT  # copy constant present for wiring tests
