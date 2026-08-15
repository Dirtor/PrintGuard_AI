"""Unit tests for STL geometry parsing."""

from pathlib import Path

from services.ml.features.geometry import extract_geometry_features

ROOT = Path(__file__).resolve().parents[2]
CUBE = ROOT / "data/test/samples/stl/cube_20mm.stl"
DOGBONE = (
    ROOT
    / "data/raw/external/stl_paired_candidates/samples/astm_d638_typeIV_approx.stl"
)


def test_ascii_cube_triangle_count_is_small():
    feats = extract_geometry_features(str(CUBE))
    assert feats["triangle_count"] == 4
    assert feats["complexity"] == "low"
    assert "parse_warning" not in feats
    assert feats["extents_mm"] is not None
    assert feats["extents_mm"][0] == 20.0


def test_dogbone_approx_has_sane_count_and_long_aspect():
    feats = extract_geometry_features(str(DOGBONE))
    assert 100 < feats["triangle_count"] < 50_000
    assert feats["aspect_ratio"] >= 3.0
    assert feats["extents_mm"][0] >= 60.0
