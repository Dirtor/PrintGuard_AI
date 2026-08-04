"""Shared feature definitions and normalization for the baseline XGBoost model."""

FEATURE_COLUMNS = [
    "layer_height",
    "wall_thickness",
    "infill_density",
    "infill_pattern",
    "nozzle_temperature",
    "bed_temperature",
    "print_speed",
    "material",
    "fan_speed",
]

DEFAULT_FEATURES = {
    "layer_height": 0.2,
    "wall_thickness": 2,
    "infill_density": 79,
    "infill_pattern": "grid",
    "nozzle_temperature": 220,
    "bed_temperature": 65,
    "print_speed": 40,
    "material": "abs",
    "fan_speed": 25,
}


def encode_material(value) -> int:
    if isinstance(value, (int, float)) and value in (0, 1):
        return int(value)
    text = str(value).strip().lower()
    mapping = {"abs": 0, "pla": 1}
    if text not in mapping:
        raise ValueError(f"Unsupported material value: {text}")
    return mapping[text]


def encode_infill_pattern(value) -> int:
    if isinstance(value, (int, float)) and value in (0, 1):
        return int(value)
    text = str(value).strip().lower()
    mapping = {"grid": 0, "honeycomb": 1}
    if text not in mapping:
        raise ValueError(f"Unsupported infill pattern value: {text}")
    return mapping[text]


def normalize_features(raw: dict) -> dict:
    """Convert raw slicer parameters into model-ready numeric features."""
    merged = {**DEFAULT_FEATURES, **{k: v for k, v in raw.items() if v is not None}}

    layer_height = float(merged["layer_height"])
    if layer_height <= 1.0:
        layer_height *= 100

    return {
        "layer_height": layer_height,
        "wall_thickness": float(merged["wall_thickness"]),
        "infill_density": int(merged["infill_density"]),
        "infill_pattern": encode_infill_pattern(merged["infill_pattern"]),
        "nozzle_temperature": int(merged["nozzle_temperature"]),
        "bed_temperature": int(merged["bed_temperature"]),
        "print_speed": int(merged["print_speed"]),
        "material": encode_material(merged["material"]),
        "fan_speed": int(merged["fan_speed"]),
    }


def features_to_vector(features: dict) -> list[float]:
    normalized = normalize_features(features)
    return [float(normalized[column]) for column in FEATURE_COLUMNS]
