from __future__ import annotations

from packages.shared.failure_types import (
    CATEGORY_LABELS,
    FAILURE_CATEGORY,
    FailureCategory,
    FailureType,
    category_label,
    failure_label,
)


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

    # Geometry
    if infill < 20:
        add(85, FailureType.SUPPORT_FAILURE)
        add(80, FailureType.POOR_BRIDGING)
    elif infill < 35:
        add(55, FailureType.SUPPORT_FAILURE)
    if speed > 70 and infill < 40:
        add(60, FailureType.POOR_BRIDGING)
    if layer_height > 0.26 and speed > 55:
        add(58, FailureType.OVERHANG_SAG)

    # Equipment
    if nozzle < 175:
        add(78, FailureType.NOZZLE_CLOG)
    if speed > 100:
        add(72, FailureType.FILAMENT_GRIND)

    if risk_score >= 75:
        add(40, FailureType.DELAMINATION)
        add(35, FailureType.WARPING)

    return scored


def _default_failures(risk_score: float) -> list[FailureType]:
    if risk_score >= 70:
        return [
            FailureType.WARPING,
            FailureType.DELAMINATION,
            FailureType.LAYER_SHIFT,
        ]
    if risk_score >= 40:
        return [
            FailureType.POOR_FIRST_LAYER,
            FailureType.POOR_BRIDGING,
            FailureType.STRINGING,
        ]
    return [
        FailureType.POOR_FIRST_LAYER,
        FailureType.POOR_TOP_SURFACE,
    ]


def infer_failure_types(features: dict, risk_score: float, max_items: int = 6) -> list[str]:
    """Infer ranked human-readable failure types from print parameters."""
    scored = _score_rules(features, risk_score)
    if not scored:
        return [failure_label(item) for item in _default_failures(risk_score)]

    scored.sort(key=lambda item: item[0], reverse=True)
    seen_categories: set[FailureCategory] = set()
    labels: list[str] = []

    for _, failure in scored:
        category = FAILURE_CATEGORY[failure]
        label = failure_label(failure)
        if category in seen_categories and label in labels:
            continue
        if label in labels:
            continue
        labels.append(label)
        seen_categories.add(category)
        if len(labels) >= max_items:
            break

    return labels


def infer_failure_categories(features: dict, risk_score: float, max_items: int = 4) -> list[str]:
    """Return primary failure categories for the predicted failure modes."""
    scored = _score_rules(features, risk_score)
    if not scored:
        return [category_label(FailureCategory.ADHESION)]

    scored.sort(key=lambda item: item[0], reverse=True)
    categories: list[str] = []
    for _, failure in scored:
        label = category_label(FAILURE_CATEGORY[failure])
        if label not in categories:
            categories.append(label)
        if len(categories) >= max_items:
            break
    return categories
