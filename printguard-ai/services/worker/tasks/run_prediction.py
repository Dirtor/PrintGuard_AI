from __future__ import annotations

from pathlib import Path

from services.ml.features.gcode import extract_gcode_features
from services.ml.features.geometry import extract_geometry_features
from services.ml.features.slicer_params import METADATA_KEYS, build_feature_vector
from services.ml.inference.explainer import explain_prediction
from services.ml.inference.predictor import predict


GCODE_EXTENSIONS = {".gcode", ".gco", ".nc"}


def analyze_stl(file_path: str) -> dict:
    """Extract geometry metadata and default slicer parameters from an STL file."""
    return extract_geometry_features(file_path)


def extract_gcode(file_path: str) -> dict:
    """Extract slicer parameters from a G-code file."""
    return extract_gcode_features(file_path)


def run_prediction(
    file_path: str,
    job_id: str | None = None,
    print_params: dict | None = None,
) -> dict:
    """End-to-end prediction pipeline: extract features, predict, explain."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    if not print_params:
        raise ValueError("print_params is required")
    if str(print_params.get("material", "")).strip().lower() == "petg":
        raise ValueError("PETG core risk prediction is not yet validated")

    suffix = path.suffix.lower()
    if suffix == ".stl":
        raw_features = analyze_stl(str(path))
    elif suffix in GCODE_EXTENSIONS:
        raw_features = extract_gcode(str(path))
    else:
        raise ValueError(f"Unsupported file type for prediction: {suffix}")

    feature_vector = build_feature_vector(raw_features, user_params=print_params)
    geometry_context = {k: raw_features[k] for k in METADATA_KEYS if k in raw_features}
    prediction = predict(feature_vector, context=geometry_context)
    explanation = explain_prediction(prediction, {**feature_vector, **geometry_context})

    return {
        "job_id": job_id,
        "file_path": str(path),
        "file_name": path.name,
        "source": raw_features.get("source", suffix.lstrip(".")),
        "extracted_features": raw_features,
        "print_params": print_params,
        **prediction,
        **explanation,
        "status": prediction["status"],
    }
