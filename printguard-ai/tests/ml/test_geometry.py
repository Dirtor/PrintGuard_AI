import struct
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from services.ml.features.geometry import extract_geometry_features


def test_ascii_stl_counts_facets_instead_of_reading_text_as_binary():
    fixture = PROJECT_ROOT / "data/test/samples/stl/cube_20mm.stl"

    result = extract_geometry_features(str(fixture))

    assert result["triangle_count"] == 4
    assert result["complexity"] == "low"


def test_binary_stl_uses_declared_triangle_count_when_size_matches(tmp_path):
    fixture = tmp_path / "two_triangles.stl"
    fixture.write_bytes(b"binary STL".ljust(80, b"\0") + struct.pack("<I", 2) + b"\0" * 100)

    result = extract_geometry_features(str(fixture))

    assert result["triangle_count"] == 2
