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
        if len(header) >= 84:
            declared_count = struct.unpack("<I", header[80:84])[0]
            expected_binary_size = 84 + declared_count * 50
            if expected_binary_size == path.stat().st_size:
                return declared_count

    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        return sum(
            1
            for line in handle
            if line.lstrip().lower().startswith("facet normal")
        )
