import re
from pathlib import Path


NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"


def _first_bounded_number(
    pattern: str,
    text: str,
    minimum: float,
    maximum: float,
    *,
    integer: bool = False,
    minimum_inclusive: bool = True,
    flags: int = re.I,
) -> int | float | None:
    for match in re.finditer(pattern, text, flags):
        value = float(match.group(1))
        above_minimum = value >= minimum if minimum_inclusive else value > minimum
        if not above_minimum or value > maximum:
            continue
        if integer:
            if not value.is_integer():
                continue
            return int(value)
        return value
    return None


def _metadata_number(
    text: str,
    name: str,
    minimum: float,
    maximum: float,
    *,
    integer: bool = False,
    minimum_inclusive: bool = True,
) -> int | float | None:
    pattern = rf"^\s*;?\s*{re.escape(name)}\s*=\s*({NUMBER})\s*$"
    return _first_bounded_number(
        pattern,
        text,
        minimum,
        maximum,
        integer=integer,
        minimum_inclusive=minimum_inclusive,
        flags=re.I | re.M,
    )


def _metadata_text(text: str, name: str) -> str | None:
    pattern = rf"^\s*;?\s*{re.escape(name)}\s*=\s*(.*?)\s*$"
    match = re.search(pattern, text, re.I | re.M)
    if not match:
        return None
    value = match.group(1).strip().lower()
    return value or None


def _extrusion_print_speed(text: str) -> int | None:
    speeds = []
    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0]
        if not re.match(r"^\s*G1(?:\s|$)", line, re.I):
            continue
        extrusion = re.search(rf"(?:^|\s)E({NUMBER})(?=\s|$)", line, re.I)
        feedrate = re.search(rf"(?:^|\s)F({NUMBER})(?=\s|$)", line, re.I)
        if not extrusion or not feedrate or float(extrusion.group(1)) <= 0:
            continue
        speed = float(feedrate.group(1)) / 60.0
        if 1 <= speed <= 200:
            speeds.append(speed)
    return int(round(max(speeds))) if speeds else None


def extract_gcode_features(gcode_path: str) -> dict:
    """Parse valid common slicer parameters from a G-code file."""
    path = Path(gcode_path)
    text = path.read_text(encoding="utf-8", errors="ignore")

    features = {
        "source": "gcode",
        "file_name": path.name,
    }

    nozzle_temperature = _metadata_number(
        text,
        "nozzle_temperature",
        150,
        300,
        integer=True,
    )
    if nozzle_temperature is None:
        nozzle_temperature = _first_bounded_number(
            rf"\bM10[49]\b[^\n;]*\bS({NUMBER})(?![\d.])",
            text,
            150,
            300,
            integer=True,
        )
    if nozzle_temperature is not None:
        features["nozzle_temperature"] = nozzle_temperature

    bed_temperature = _metadata_number(
        text,
        "bed_temperature",
        0,
        150,
        integer=True,
    )
    if bed_temperature is None:
        bed_temperature = _first_bounded_number(
            rf"\bM1[49]0\b[^\n;]*\bS({NUMBER})(?![\d.])",
            text,
            0,
            150,
            integer=True,
        )
    if bed_temperature is not None:
        features["bed_temperature"] = bed_temperature

    layer_height = _metadata_number(
        text,
        "layer_height",
        0,
        1.0,
        minimum_inclusive=False,
    )
    if layer_height is not None:
        features["layer_height"] = layer_height

    print_speed = _metadata_number(
        text,
        "print_speed",
        1,
        200,
        integer=True,
    )
    if print_speed is None:
        print_speed = _extrusion_print_speed(text)
    if print_speed is not None:
        features["print_speed"] = print_speed

    infill_density = _metadata_number(
        text,
        "infill_density",
        0,
        100,
        integer=True,
    )
    if infill_density is not None:
        features["infill_density"] = infill_density

    infill_pattern = _metadata_text(text, "infill_pattern")
    if infill_pattern is not None:
        features["infill_pattern"] = infill_pattern

    wall_thickness = _metadata_number(
        text,
        "wall_thickness",
        0,
        10,
        minimum_inclusive=False,
    )
    if wall_thickness is not None:
        features["wall_thickness"] = wall_thickness

    fan_speed = _metadata_number(
        text,
        "fan_speed",
        0,
        100,
        integer=True,
    )
    if fan_speed is not None:
        features["fan_speed"] = fan_speed

    material = _metadata_text(text, "filament_type")
    if material is not None:
        features["material"] = material

    return features
