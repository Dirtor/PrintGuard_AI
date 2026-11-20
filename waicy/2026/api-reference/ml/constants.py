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

# Fallback only (missing routing.json entry or untrained metric).
# Trained heads write the highest cross-validated R² algo into storage/models/routing.json.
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


# Equal CV scores: interpolate (trees/boosting) before kNN memorization.
_CV_TIE_RANK = {
    "extra_trees": 0,
    "gradient_boosting": 1,
    "random_forest": 2,
    "knn": 3,
    "decision_tree": 4,
}


def select_best_algo(r2_by_algo: dict[str, float]) -> str:
    if not r2_by_algo:
        raise ValueError("r2_by_algo is empty")
    return max(
        r2_by_algo,
        key=lambda name: (float(r2_by_algo[name]), -_CV_TIE_RANK.get(name, 99)),
    )


def routing_from_cv(meta: dict) -> dict[str, dict[str, str]]:
    """Paper fallback, overwritten by the best CV algo for every trained head."""
    routing = {mat: dict(algos) for mat, algos in DEFAULT_ROUTING.items()}
    for material, metrics in meta.items():
        for metric, info in (metrics or {}).items():
            r2 = (info or {}).get("r2") or {}
            if not r2:
                continue
            routing.setdefault(material, {})[metric] = select_best_algo(r2)
    return routing
