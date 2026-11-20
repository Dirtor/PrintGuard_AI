"""Map external infill pattern labels onto the API/model enum."""

from __future__ import annotations

from typing import Literal

ModelInfillPattern = Literal["grid", "honeycomb"]

INFILL_PATTERN_MAP: dict[str, ModelInfillPattern] = {
    "grid": "grid",
    "honeycomb": "honeycomb",
    "combs": "honeycomb",
    "triangle": "honeycomb",
    "lateral": "grid",
}


def map_infill_pattern(raw: str | None) -> tuple[ModelInfillPattern, bool]:
    """Return (mapped_pattern, pattern_unmapped).

    Unknown values fall back to grid with pattern_unmapped=True.
    """
    key = str(raw or "").strip().lower()
    if key in INFILL_PATTERN_MAP:
        return INFILL_PATTERN_MAP[key], False
    return "grid", True
