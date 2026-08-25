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


def _closed_cube_stl(size: float = 20.0) -> str:
    s = size
    faces = [
        # -Z bed (outward -Z)
        [(0, 0, 0), (0, s, 0), (s, s, 0)],
        [(0, 0, 0), (s, s, 0), (s, 0, 0)],
        # +Z
        [(0, 0, s), (s, 0, s), (s, s, s)],
        [(0, 0, s), (s, s, s), (0, s, s)],
        # -Y
        [(0, 0, 0), (s, 0, 0), (s, 0, s)],
        [(0, 0, 0), (s, 0, s), (0, 0, s)],
        # +Y
        [(0, s, 0), (0, s, s), (s, s, s)],
        [(0, s, 0), (s, s, s), (s, s, 0)],
        # -X
        [(0, 0, 0), (0, 0, s), (0, s, s)],
        [(0, 0, 0), (0, s, s), (0, s, 0)],
        # +X
        [(s, 0, 0), (s, s, 0), (s, s, s)],
        [(s, 0, 0), (s, s, s), (s, 0, s)],
    ]
    lines = ["solid cube"]
    for a, b, c in faces:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        lines.append(f"      vertex {a[0]} {a[1]} {a[2]}")
        lines.append(f"      vertex {b[0]} {b[1]} {b[2]}")
        lines.append(f"      vertex {c[0]} {c[1]} {c[2]}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append("endsolid cube")
    return "\n".join(lines) + "\n"


def test_closed_cube_has_bed_contact_and_no_overhang(tmp_path):
    stl = tmp_path / "cube.stl"
    stl.write_text(_closed_cube_stl(20.0))
    feats = extract_geometry_features(str(stl))
    assert feats["triangle_count"] == 12
    assert feats["min_extent_mm"] == 20.0
    assert feats["bed_contact_mm2"] == 400.0
    assert feats["overhang_ratio"] == 0.0
