#!/usr/bin/env python3
"""Generate small ASCII STL fixtures for batch prediction tests."""

from __future__ import annotations

from pathlib import Path

OUT_DIR = Path(__file__).resolve().parents[1] / "data" / "test" / "samples" / "stl"


def write_stl(path: Path, name: str, triangles: list[tuple[tuple[float, float, float], ...]]) -> None:
    lines = [f"solid {name}"]
    for tri in triangles:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        for x, y, z in tri:
            lines.append(f"      vertex {x} {y} {z}")
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append(f"endsolid {name}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def cube(name: str, size: float = 20.0) -> list[tuple[tuple[float, float, float], ...]]:
    s = size
    return [
        ((0, 0, 0), (s, 0, 0), (s, s, 0)),
        ((0, 0, 0), (s, s, 0), (0, s, 0)),
        ((0, 0, s), (s, s, s), (s, 0, s)),
        ((0, 0, s), (0, s, s), (s, s, s)),
    ]


def tall_tower() -> list[tuple[tuple[float, float, float], ...]]:
    return cube("tower", 10.0) + [
        ((0, 0, 10), (10, 0, 10), (10, 10, 10)),
        ((0, 0, 10), (10, 10, 10), (0, 10, 10)),
        ((0, 0, 20), (10, 10, 20), (10, 0, 20)),
        ((0, 0, 20), (0, 10, 20), (10, 10, 20)),
    ]


def thin_plate() -> list[tuple[tuple[float, float, float], ...]]:
    return [
        ((0, 0, 0), (40, 0, 0), (40, 40, 0)),
        ((0, 0, 0), (40, 40, 0), (0, 40, 0)),
        ((0, 0, 1), (40, 40, 1), (40, 0, 1)),
        ((0, 0, 1), (0, 40, 1), (40, 40, 1)),
    ]


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    fixtures = {
        "cube_20mm.stl": cube("cube"),
        "tall_tower.stl": tall_tower(),
        "thin_plate.stl": thin_plate(),
    }
    for filename, tris in fixtures.items():
        write_stl(OUT_DIR / filename, filename.replace(".stl", ""), tris)
        print(f"Wrote {OUT_DIR / filename}")


if __name__ == "__main__":
    main()
