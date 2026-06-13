import struct
from pathlib import Path

from services.ml.features.common import DEFAULT_FEATURES


def extract_geometry_features(stl_path: str) -> dict:
    """Extract lightweight STL metadata and fall back to default slicer parameters."""
    path = Path(stl_path)
    triangle_count = _read_triangle_count(path)
    file_size = path.stat().st_size

    complexity = "high" if triangle_count > 100_000 else "medium" if triangle_count > 20_000 else "low"

    return {
        "source": "stl",
        "file_name": path.name,
        "triangle_count": triangle_count,
        "file_size_bytes": file_size,
        "complexity": complexity,
        **DEFAULT_FEATURES,
    }


def _read_triangle_count(path: Path) -> int:
    if path.suffix.lower() != ".stl":
        return 0

    with path.open("rb") as handle:
        header = handle.read(84)
        if len(header) < 84:
            return 0
        return struct.unpack("<I", header[80:84])[0]
