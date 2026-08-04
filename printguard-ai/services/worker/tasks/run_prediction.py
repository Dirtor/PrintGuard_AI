from __future__ import annotations

from pathlib import Path

from services.ml.features.common import FEATURE_COLUMNS
from services.ml.features.gcode import extract_gcode_features
from services.ml.features.geometry import extract_geometry_features
from services.ml.features.slicer_params import (
    METADATA_KEYS,
    build_effective_print_params,
    build_feature_vector,
)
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

    suffix = path.suffix.lower()
    if suffix == ".stl":
        if not print_params:
            raise ValueError(
                "STL prediction requires print parameters or a slicer profile"
            )
        missing_parameters = [
            name for name in FEATURE_COLUMNS if print_params.get(name) is None
        ]
        if missing_parameters:
            raise ValueError(
                "STL prediction requires complete print parameters or a slicer "
                f"profile; missing: {', '.join(missing_parameters)}"
            )
        raw_features = analyze_stl(str(path))
        parameter_source = "user"
        defaulted_parameters = []
    elif suffix in GCODE_EXTENSIONS:
        raw_features = extract_gcode(str(path))
        parameter_source = (
            "gcode+user_overrides" if print_params else "gcode+defaults"
        )
        defaulted_parameters = [
            name
            for name in FEATURE_COLUMNS
            if raw_features.get(name) is None
            and (not print_params or print_params.get(name) is None)
        ]
    else:
        raise ValueError(f"Unsupported file type for prediction: {suffix}")

    effective_print_params = build_effective_print_params(
        raw_features,
        user_params=print_params,
    )
    material = str(effective_print_params["material"]).strip().lower()
    if material == "petg":
        raise ValueError("PETG core risk prediction is not yet validated")
    if material not in {"pla", "abs"}:
        raise ValueError(f"Unsupported material for core risk prediction: {material}")
    infill_pattern = str(effective_print_params["infill_pattern"]).strip().lower()
    if infill_pattern not in {"grid", "honeycomb"}:
        raise ValueError(
            "Unsupported infill pattern for core risk prediction: "
            f"{infill_pattern}"
        )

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
        "effective_print_params": effective_print_params,
        "parameter_source": parameter_source,
        "defaulted_parameters": defaulted_parameters,
        **prediction,
        **explanation,
        "status": prediction["status"],
    }
