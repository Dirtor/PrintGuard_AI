from __future__ import annotations

from enum import Enum


class FailureCategory(str, Enum):
    """Primary failure categories (MDPI ME troubleshooting taxonomy)."""

    ADHESION = "adhesion"
    THERMAL = "thermal"
    LAYER_BONDING = "layer_bonding"
    EXTRUSION = "extrusion"
    MOTION = "motion"
    SURFACE = "surface"
    GEOMETRY = "geometry"
    EQUIPMENT = "equipment"


class FailureType(str, Enum):
    """Detailed FDM failure modes mapped to a primary category."""

    # Adhesion / first layer
    POOR_FIRST_LAYER = "poor_first_layer_adhesion"
    ELEPHANTS_FOOT = "elephants_foot"
    SPAGHETTI = "spaghetti_monster"

    # Thermal stress
    WARPING = "warping"
    CURLING = "curling_corners"

    # Layer bonding
    DELAMINATION = "layer_separation"
    SKIPPED_LAYERS = "skipped_layers"

    # Extrusion
    UNDER_EXTRUSION = "under_extrusion"
    OVER_EXTRUSION = "over_extrusion"
    INCONSISTENT_EXTRUSION = "inconsistent_extrusion"

    # Motion / mechanics
    LAYER_SHIFT = "layer_shift"
    RINGING = "ringing_ghosting"
    DIMENSIONAL_ERROR = "dimensional_inaccuracy"

    # Surface quality
    STRINGING = "stringing_oozing"
    BLOBS_ZITS = "blobs_zits"
    PILLOWING = "pillowing"
    POOR_TOP_SURFACE = "poor_top_surface"

    # Geometry / overhangs
    POOR_BRIDGING = "poor_bridging"
    SUPPORT_FAILURE = "support_failure"
    OVERHANG_SAG = "overhang_sagging"

    # Equipment
    NOZZLE_CLOG = "nozzle_clog"
    FILAMENT_GRIND = "filament_grinding"

    # Legacy aliases (backward compatible)
    FIRST_LAYER = "first_layer_failure"
    SUPPORT_COLLAPSE = "support_collapse"


FAILURE_CATEGORY: dict[FailureType, FailureCategory] = {
    FailureType.POOR_FIRST_LAYER: FailureCategory.ADHESION,
    FailureType.ELEPHANTS_FOOT: FailureCategory.ADHESION,
    FailureType.SPAGHETTI: FailureCategory.ADHESION,
    FailureType.FIRST_LAYER: FailureCategory.ADHESION,
    FailureType.WARPING: FailureCategory.THERMAL,
    FailureType.CURLING: FailureCategory.THERMAL,
    FailureType.DELAMINATION: FailureCategory.LAYER_BONDING,
    FailureType.SKIPPED_LAYERS: FailureCategory.LAYER_BONDING,
    FailureType.UNDER_EXTRUSION: FailureCategory.EXTRUSION,
    FailureType.OVER_EXTRUSION: FailureCategory.EXTRUSION,
    FailureType.INCONSISTENT_EXTRUSION: FailureCategory.EXTRUSION,
    FailureType.LAYER_SHIFT: FailureCategory.MOTION,
    FailureType.RINGING: FailureCategory.MOTION,
    FailureType.DIMENSIONAL_ERROR: FailureCategory.MOTION,
    FailureType.STRINGING: FailureCategory.SURFACE,
    FailureType.BLOBS_ZITS: FailureCategory.SURFACE,
    FailureType.PILLOWING: FailureCategory.SURFACE,
    FailureType.POOR_TOP_SURFACE: FailureCategory.SURFACE,
    FailureType.POOR_BRIDGING: FailureCategory.GEOMETRY,
    FailureType.SUPPORT_FAILURE: FailureCategory.GEOMETRY,
    FailureType.SUPPORT_COLLAPSE: FailureCategory.GEOMETRY,
    FailureType.OVERHANG_SAG: FailureCategory.GEOMETRY,
    FailureType.NOZZLE_CLOG: FailureCategory.EQUIPMENT,
    FailureType.FILAMENT_GRIND: FailureCategory.EQUIPMENT,
}


FAILURE_LABELS: dict[FailureType, str] = {
    FailureType.POOR_FIRST_LAYER: "Poor First Layer Adhesion",
    FailureType.ELEPHANTS_FOOT: "Elephant's Foot",
    FailureType.SPAGHETTI: "Spaghetti / Detached Print",
    FailureType.FIRST_LAYER: "First Layer Failure",
    FailureType.WARPING: "Warping",
    FailureType.CURLING: "Curling Corners",
    FailureType.DELAMINATION: "Layer Separation (Delamination)",
    FailureType.SKIPPED_LAYERS: "Skipped Layers",
    FailureType.UNDER_EXTRUSION: "Under-Extrusion",
    FailureType.OVER_EXTRUSION: "Over-Extrusion",
    FailureType.INCONSISTENT_EXTRUSION: "Inconsistent Extrusion",
    FailureType.LAYER_SHIFT: "Layer Shift",
    FailureType.RINGING: "Ringing / Ghosting",
    FailureType.DIMENSIONAL_ERROR: "Dimensional Inaccuracy",
    FailureType.STRINGING: "Stringing / Oozing",
    FailureType.BLOBS_ZITS: "Blobs / Zits",
    FailureType.PILLOWING: "Pillowing (Top Surface)",
    FailureType.POOR_TOP_SURFACE: "Poor Top Surface",
    FailureType.POOR_BRIDGING: "Poor Bridging",
    FailureType.SUPPORT_FAILURE: "Support Failure",
    FailureType.SUPPORT_COLLAPSE: "Support Collapse",
    FailureType.OVERHANG_SAG: "Overhang Sagging",
    FailureType.NOZZLE_CLOG: "Nozzle Clog",
    FailureType.FILAMENT_GRIND: "Filament Grinding",
}


CATEGORY_LABELS: dict[FailureCategory, str] = {
    FailureCategory.ADHESION: "Adhesion & First Layer",
    FailureCategory.THERMAL: "Thermal Stress",
    FailureCategory.LAYER_BONDING: "Layer Bonding",
    FailureCategory.EXTRUSION: "Extrusion",
    FailureCategory.MOTION: "Motion & Accuracy",
    FailureCategory.SURFACE: "Surface Quality",
    FailureCategory.GEOMETRY: "Geometry & Overhangs",
    FailureCategory.EQUIPMENT: "Equipment",
}


def failure_label(failure_type: FailureType) -> str:
    return FAILURE_LABELS.get(failure_type, failure_type.value.replace("_", " ").title())


def category_label(category: FailureCategory) -> str:
    return CATEGORY_LABELS.get(category, category.value.replace("_", " ").title())
