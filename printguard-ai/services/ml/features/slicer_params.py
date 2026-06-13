from __future__ import annotations

from services.ml.features.common import DEFAULT_FEATURES, normalize_features


def extract_slicer_params(profile: dict | None = None) -> dict:
    """Merge extracted file metadata with baseline slicer defaults."""
    merged = {**DEFAULT_FEATURES, **(profile or {})}
    return normalize_features(merged)


def build_feature_vector(raw_features: dict) -> dict:
    """Return normalized features used by the baseline model."""
    return normalize_features(raw_features)
