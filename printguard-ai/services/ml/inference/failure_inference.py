from __future__ import annotations

from packages.shared.failure_types import (
    FAILURE_CATEGORY,
    FailureCategory,
    FailureType,
    category_label,
    failure_label,
)
from services.ml.inference.failure_guidance import guidance_for_failure


def _layer_height_mm(features: dict) -> float:
    layer_height = float(features.get("layer_height", 20.0))
    return layer_height / 100.0 if layer_height > 1.0 else layer_height


def _material_name(features: dict) -> str:
    material = features.get("material", 0)
    if isinstance(material, str):
        return material.strip().lower()
    return "pla" if material == 1 else "abs"


def _score_rules(features: dict, risk_score: float) -> list[tuple[int, FailureType]]:
    """Return failure candidates with priority scores (higher = more likely)."""
    layer_height = _layer_height_mm(features)
    material = _material_name(features)
    bed = int(features.get("bed_temperature", 65))
    nozzle = int(features.get("nozzle_temperature", 220))
    speed = int(features.get("print_speed", 40))
    infill = int(features.get("infill_density", 79))
    fan = int(features.get("fan_speed", 25))
    complexity = str(features.get("complexity", "low")).lower()
    triangle_count = int(features.get("triangle_count", 0))

    scored: list[tuple[int, FailureType]] = []

    def add(score: int, failure: FailureType) -> None:
        if score > 0:
            scored.append((score, failure))

    # Adhesion
    if bed < 50 and material == "pla":
        add(90, FailureType.POOR_FIRST_LAYER)
    if bed < 70 and material == "abs":
        add(85, FailureType.POOR_FIRST_LAYER)
    if nozzle < 180:
        add(80, FailureType.POOR_FIRST_LAYER)
    if bed > 95 and layer_height <= 0.2:
        add(55, FailureType.ELEPHANTS_FOOT)
    if risk_score >= 70 and (bed < 55 or speed > 80):
        add(75, FailureType.SPAGHETTI)

    # Thermal
    if material == "abs" and (bed < 80 or fan > 30):
        add(88, FailureType.WARPING)
    if material == "abs" and risk_score >= 55:
        add(70, FailureType.WARPING)
    if nozzle > 245 and fan < 40:
        add(60, FailureType.CURLING)
    if fan > 80 and material == "abs":
        add(72, FailureType.WARPING)

    # Layer bonding
    if layer_height > 0.28:
        add(85, FailureType.DELAMINATION)
    if nozzle < 190 and layer_height > 0.24:
        add(65, FailureType.DELAMINATION)
    if speed > 90 and layer_height > 0.22:
        add(55, FailureType.SKIPPED_LAYERS)

    # Extrusion
    if nozzle < 180:
        add(82, FailureType.UNDER_EXTRUSION)
    if speed > 85 and nozzle < 210:
        add(70, FailureType.UNDER_EXTRUSION)
    if nozzle > 260:
        add(55, FailureType.OVER_EXTRUSION)
    if speed > 70 and (layer_height > 0.3 or layer_height < 0.12):
        add(50, FailureType.INCONSISTENT_EXTRUSION)

    # Motion
    if speed > 70:
        add(80, FailureType.LAYER_SHIFT)
    if speed > 85:
        add(75, FailureType.RINGING)
    if speed > 75 and layer_height > 0.25:
        add(55, FailureType.DIMENSIONAL_ERROR)

    # Surface
    if nozzle > 230 and material == "pla":
        add(65, FailureType.STRINGING)
    if nozzle > 250:
        add(60, FailureType.STRINGING)
    if speed > 60 and nozzle > 235:
        add(50, FailureType.BLOBS_ZITS)
    if infill < 25 and layer_height >= 0.2:
        add(70, FailureType.PILLOWING)
    if infill < 30:
        add(55, FailureType.POOR_TOP_SURFACE)

    # Geometry (parameters)
    if infill < 20:
        add(85, FailureType.SUPPORT_FAILURE)
        add(80, FailureType.POOR_BRIDGING)
    elif infill < 35:
        add(55, FailureType.SUPPORT_FAILURE)
    if speed > 70 and infill < 40:
        add(60, FailureType.POOR_BRIDGING)
    if layer_height > 0.26 and speed > 55:
        add(58, FailureType.OVERHANG_SAG)

    # Geometry (STL metadata)
    if complexity == "high" or triangle_count > 100_000:
        add(68, FailureType.SUPPORT_FAILURE)
        add(62, FailureType.POOR_BRIDGING)
        add(58, FailureType.RINGING)
        add(52, FailureType.OVERHANG_SAG)
    elif complexity == "medium" or triangle_count > 20_000:
        add(48, FailureType.POOR_BRIDGING)
        add(45, FailureType.OVERHANG_SAG)

    # Equipment
    if nozzle < 175:
        add(78, FailureType.NOZZLE_CLOG)
    if speed > 100:
        add(72, FailureType.FILAMENT_GRIND)

    if risk_score >= 75:
        add(40, FailureType.DELAMINATION)
        add(35, FailureType.WARPING)

    return scored


def _default_failures(risk_score: float) -> list[tuple[int, FailureType]]:
    if risk_score >= 70:
        return [
            (75, FailureType.WARPING),
            (72, FailureType.DELAMINATION),
            (68, FailureType.LAYER_SHIFT),
        ]
    if risk_score >= 40:
        return [
            (60, FailureType.POOR_FIRST_LAYER),
            (55, FailureType.POOR_BRIDGING),
            (52, FailureType.STRINGING),
        ]
    return [
        (45, FailureType.POOR_FIRST_LAYER),
        (40, FailureType.POOR_TOP_SURFACE),
    ]


def _merge_scores(scored: list[tuple[int, FailureType]]) -> dict[FailureType, int]:
    merged: dict[FailureType, int] = {}
    for score, failure in scored:
        merged[failure] = max(merged.get(failure, 0), score)
    return merged


def analyze_failures(
    features: dict,
    risk_score: float,
    max_items: int = 8,
) -> list[dict]:
    """Build structured failure analysis with likelihood, reason, and recommendation."""
    scored = _score_rules(features, risk_score)
    if not scored:
        merged = _merge_scores(_default_failures(risk_score))
    else:
        merged = _merge_scores(scored)

    ranked = sorted(merged.items(), key=lambda item: item[1], reverse=True)[:max_items]
    analysis: list[dict] = []

    for failure, score in ranked:
        guidance = guidance_for_failure(failure, features)
        analysis.append(
            {
                "type": failure_label(failure),
                "type_id": failure.value,
                "category": category_label(FAILURE_CATEGORY[failure]),
                "likelihood": int(min(95, max(25, score))),
                "reason": guidance["reason"],
                "recommendation": guidance["recommendation"],
            }
        )

    return analysis


def infer_failure_types(features: dict, risk_score: float, max_items: int = 8) -> list[str]:
    """Infer ranked human-readable failure types from print parameters."""
    return [item["type"] for item in analyze_failures(features, risk_score, max_items)]


def infer_failure_categories(features: dict, risk_score: float, max_items: int = 6) -> list[str]:
    """Return primary failure categories for the predicted failure modes."""
    analysis = analyze_failures(features, risk_score, max_items=max_items * 2)
    if not analysis:
        return [category_label(FailureCategory.ADHESION)]

    categories: list[str] = []
    for item in analysis:
        label = item["category"]
        if label not in categories:
            categories.append(label)
        if len(categories) >= max_items:
            break
    return categories
