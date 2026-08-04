from __future__ import annotations

from services.ml.features.common import DEFAULT_FEATURES, FEATURE_COLUMNS, normalize_features

METADATA_KEYS = {
    "source",
    "file_name",
    "triangle_count",
    "file_size_bytes",
    "complexity",
}


def merge_file_and_user_features(file_features: dict, user_params: dict) -> dict:
    """Combine file metadata with user-selected slicer parameters."""
    merged = {k: v for k, v in file_features.items() if k in METADATA_KEYS}
    file_slicer = {k: v for k, v in file_features.items() if k in FEATURE_COLUMNS}
    merged.update(file_slicer)
    merged.update({k: v for k, v in user_params.items() if v is not None})
    return merged


def extract_slicer_params(profile: dict | None = None) -> dict:
    """Merge user profile with defaults (legacy helper for scripts)."""
    merged = {**DEFAULT_FEATURES, **(profile or {})}
    return normalize_features(merged)


def build_effective_print_params(
    raw_features: dict,
    user_params: dict | None = None,
) -> dict:
    """Return engineering-unit settings after file, user, and default precedence."""
    effective = dict(DEFAULT_FEATURES)
    effective.update(
        {
            name: raw_features[name]
            for name in FEATURE_COLUMNS
            if raw_features.get(name) is not None
        }
    )
    if user_params:
        effective.update(
            {
                name: user_params[name]
                for name in FEATURE_COLUMNS
                if user_params.get(name) is not None
            }
        )
    return effective


def build_feature_vector(raw_features: dict, user_params: dict | None = None) -> dict:
    """Return normalized features used by the baseline model."""
    effective = build_effective_print_params(raw_features, user_params)
    return normalize_features(effective)
