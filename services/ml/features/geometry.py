import struct
from pathlib import Path


def extract_geometry_features(stl_path: str) -> dict:
    """Extract lightweight STL metadata (slicer params come from user input)."""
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
    }


def _read_triangle_count(path: Path) -> int:
    if path.suffix.lower() != ".stl":
        return 0

    with path.open("rb") as handle:
        header = handle.read(84)
        if len(header) < 84:
            return 0
        return struct.unpack("<I", header[80:84])[0]
