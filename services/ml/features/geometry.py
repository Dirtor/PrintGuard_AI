"""STL geometry feature extraction (stdlib only)."""

from __future__ import annotations

import re
import struct
from pathlib import Path


def extract_geometry_features(stl_path: str) -> dict:
    """Extract STL metadata; slicer params come from user input elsewhere."""
    path = Path(stl_path)
    parsed = _parse_stl(path)
    triangle_count = int(parsed["triangle_count"])
    file_size = path.stat().st_size
    complexity = (
        "high"
        if triangle_count > 100_000
        else "medium"
        if triangle_count > 20_000
        else "low"
    )

    out = {
        "source": "stl",
        "file_name": path.name,
        "triangle_count": triangle_count,
        "file_size_bytes": file_size,
        "complexity": complexity,
        "bbox_mm": parsed.get("bbox_mm"),
        "extents_mm": parsed.get("extents_mm"),
        "aspect_ratio": parsed.get("aspect_ratio"),
        "volume_mm3": parsed.get("volume_mm3"),
        "volume_reliable": parsed.get("volume_reliable", False),
    }
    if parsed.get("parse_warning"):
        out["parse_warning"] = parsed["parse_warning"]
    return out


def _parse_stl(path: Path) -> dict:
    if path.suffix.lower() != ".stl":
        return {
            "triangle_count": 0,
            "bbox_mm": None,
            "extents_mm": None,
            "aspect_ratio": None,
            "volume_mm3": None,
            "volume_reliable": False,
            "parse_warning": "not_stl",
        }

    data = path.read_bytes()
    if not data:
        return {
            "triangle_count": 0,
            "bbox_mm": None,
            "extents_mm": None,
            "aspect_ratio": None,
            "volume_mm3": None,
            "volume_reliable": False,
            "parse_warning": "empty_file",
        }

    if _looks_like_ascii_stl(data):
        return _parse_ascii_stl(data)

    return _parse_binary_stl(data)


def _looks_like_ascii_stl(data: bytes) -> bool:
    # Binary headers often start with b"solid"; require facet keywords.
    head = data[:2048].lower()
    return head.lstrip().startswith(b"solid") and (
        b"facet" in head or b"endfacet" in data[:65536].lower()
    )


def _parse_ascii_stl(data: bytes) -> dict:
    try:
        text = data.decode("utf-8", errors="ignore")
    except Exception:
        text = data.decode("latin-1", errors="ignore")

    # Prefer endfacet — "facet" also matches inside "endfacet".
    triangle_count = len(re.findall(r"\bendfacet\b", text, flags=re.IGNORECASE))
    verts = [
        (float(m.group(1)), float(m.group(2)), float(m.group(3)))
        for m in re.finditer(
            r"vertex\s+([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)"
            r"\s+([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)"
            r"\s+([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)",
            text,
            flags=re.IGNORECASE,
        )
    ]
    return _mesh_stats(triangle_count, verts)


def _parse_binary_stl(data: bytes) -> dict:
    if len(data) < 84:
        return {
            "triangle_count": 0,
            "bbox_mm": None,
            "extents_mm": None,
            "aspect_ratio": None,
            "volume_mm3": None,
            "volume_reliable": False,
            "parse_warning": "nonstandard_or_corrupt_stl",
        }

    n = struct.unpack_from("<I", data, 80)[0]
    expected = 84 + 50 * n
    if expected != len(data) or n > 50_000_000:
        return {
            "triangle_count": 0,
            "bbox_mm": None,
            "extents_mm": None,
            "aspect_ratio": None,
            "volume_mm3": None,
            "volume_reliable": False,
            "parse_warning": "nonstandard_or_corrupt_stl",
        }

    verts: list[tuple[float, float, float]] = []
    offset = 84
    for _ in range(n):
        # normal (3f) + 3 vertices (9f) + attribute (H)
        floats = struct.unpack_from("<12f", data, offset)
        verts.append((floats[3], floats[4], floats[5]))
        verts.append((floats[6], floats[7], floats[8]))
        verts.append((floats[9], floats[10], floats[11]))
        offset += 50

    return _mesh_stats(n, verts)


def _mesh_stats(triangle_count: int, verts: list[tuple[float, float, float]]) -> dict:
    if not verts:
        return {
            "triangle_count": triangle_count,
            "bbox_mm": None,
            "extents_mm": None,
            "aspect_ratio": None,
            "volume_mm3": None,
            "volume_reliable": False,
        }

    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    bbox = [min(xs), min(ys), min(zs), max(xs), max(ys), max(zs)]
    extents = sorted(
        [bbox[3] - bbox[0], bbox[4] - bbox[1], bbox[5] - bbox[2]], reverse=True
    )
    eps = 1e-9
    aspect = extents[0] / max(extents[1], extents[2], eps)

    volume = None
    reliable = False
    if triangle_count > 0 and len(verts) >= triangle_count * 3:
        # Signed tetrahedron volume sum (origin-based); reliable only if closed-ish.
        vol6 = 0.0
        for i in range(triangle_count):
            a = verts[i * 3]
            b = verts[i * 3 + 1]
            c = verts[i * 3 + 2]
            vol6 += (
                a[0] * (b[1] * c[2] - b[2] * c[1])
                - a[1] * (b[0] * c[2] - b[2] * c[0])
                + a[2] * (b[0] * c[1] - b[1] * c[0])
            )
        volume = abs(vol6) / 6.0
        # Heuristic: volume should be positive and not explode vs bbox.
        bbox_vol = max(extents[0] * extents[1] * extents[2], eps)
        reliable = volume > eps and volume <= bbox_vol * 1.25

    return {
        "triangle_count": triangle_count,
        "bbox_mm": [round(x, 4) for x in bbox],
        "extents_mm": [round(x, 4) for x in extents],
        "aspect_ratio": round(aspect, 4),
        "volume_mm3": round(volume, 4) if volume is not None else None,
        "volume_reliable": reliable,
    }
