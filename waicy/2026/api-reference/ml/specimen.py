"""ASTM dogbone-likeness heuristic from mesh extents (stdlib only)."""

from __future__ import annotations

from typing import Any, Literal, Optional

SpecimenLikeness = Literal["high", "medium", "low"]

# ASTM D638 Type IV–ish envelope (mm). Retune after official dogbone lands.
LENGTH_BAND = (90.0, 130.0)
WIDTH_BAND = (10.0, 25.0)
THICKNESS_BAND = (1.0, 6.0)
HIGH_ASPECT_MIN = 4.0
MEDIUM_LENGTH_MIN = 60.0
MEDIUM_ASPECT_MIN = 3.0

CONFIDENCE_MULTIPLIER = {"high": 1.0, "medium": 0.85, "low": 0.65}
EXTRAPOLATION_RISK_POINT = (
    "Non-standard tensile specimen; mechanical values are parameter-only extrapolation"
)


def classify_specimen_likeness(
    extents_mm: Optional[list[float]],
    aspect_ratio: Optional[float] = None,
) -> SpecimenLikeness:
    """Score how much a mesh resembles a tensile coupon from sorted extents [L,W,H]."""
    if not extents_mm or len(extents_mm) < 3:
        return "low"

    length, width, thickness = (
        float(extents_mm[0]),
        float(extents_mm[1]),
        float(extents_mm[2]),
    )
    if aspect_ratio is None:
        eps = 1e-9
        aspect_ratio = length / max(width, thickness, eps)
    aspect_ratio = float(aspect_ratio)

    in_envelope = (
        LENGTH_BAND[0] <= length <= LENGTH_BAND[1]
        and WIDTH_BAND[0] <= width <= WIDTH_BAND[1]
        and THICKNESS_BAND[0] <= thickness <= THICKNESS_BAND[1]
        and aspect_ratio >= HIGH_ASPECT_MIN
    )
    if in_envelope:
        return "high"

    if length >= MEDIUM_LENGTH_MIN and aspect_ratio >= MEDIUM_ASPECT_MIN:
        return "medium"

    return "low"


def build_geometry_context(extracted_features: dict | None) -> dict[str, Any]:
    feats = extracted_features or {}
    extents = feats.get("extents_mm")
    aspect = feats.get("aspect_ratio")
    likeness = classify_specimen_likeness(extents, aspect)
    return {
        "specimen_likeness": likeness,
        "extents_mm": extents,
        "aspect_ratio": aspect,
        "bbox_mm": feats.get("bbox_mm"),
        "triangle_count": feats.get("triangle_count"),
        "volume_mm3": feats.get("volume_mm3"),
        "volume_reliable": feats.get("volume_reliable"),
    }


def adjust_confidence(base_confidence: float, likeness: SpecimenLikeness) -> float:
    scaled = float(base_confidence) * CONFIDENCE_MULTIPLIER[likeness]
    return round(max(0.15, min(1.0, scaled)), 3)
