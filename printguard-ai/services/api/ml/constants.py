from __future__ import annotations

MATERIALS = ("pla", "abs", "petg")
METRICS = (
    "load_at_peak",
    "tensile_strength",
    "reduction_area",
    "elongation",
    "hardness",
    "impact",
)
ALGOS = (
    "knn",
    "extra_trees",
    "gradient_boosting",
    "random_forest",
    "decision_tree",
)

FEATURE_COLUMNS = [
    "layer_height",
    "wall_thickness",
    "infill_density",
    "infill_pattern_grid",
    "infill_pattern_honeycomb",
    "print_speed",
    "nozzle_temperature",
    "bed_temperature",
    "fan_speed",
]

# Literature-derived routing table. RF/DT remain fallback/baseline models.
DEFAULT_ROUTING: dict[str, dict[str, str]] = {
    "pla": {
        "load_at_peak": "knn",
        "tensile_strength": "knn",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "extra_trees",
        "impact": "gradient_boosting",
    },
    "abs": {
        "load_at_peak": "extra_trees",
        "tensile_strength": "extra_trees",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "extra_trees",
        "impact": "gradient_boosting",
    },
    "petg": {
        "load_at_peak": "gradient_boosting",
        "tensile_strength": "gradient_boosting",
        "reduction_area": "gradient_boosting",
        "elongation": "gradient_boosting",
        "hardness": "knn",
        "impact": "gradient_boosting",
    },
}

METRIC_UNITS = {
    "load_at_peak": "N",
    "tensile_strength": "MPa",
    "reduction_area": "%",
    "elongation": "%",
    "hardness": "Shore D",
    "impact": "kJ/m^2",
}

METRIC_LABELS = {
    "load_at_peak": "Load at Peak",
    "tensile_strength": "Tensile Strength",
    "reduction_area": "Reduction Area",
    "elongation": "Elongation",
    "hardness": "Hardness",
    "impact": "Impact",
}


def get_preferred_algo(material: str, metric: str) -> str:
    material = material.lower()
    if material not in DEFAULT_ROUTING:
        raise KeyError(f"Unknown material: {material}")
    if metric not in DEFAULT_ROUTING[material]:
        raise KeyError(f"Unknown metric: {metric}")
    return DEFAULT_ROUTING[material][metric]
