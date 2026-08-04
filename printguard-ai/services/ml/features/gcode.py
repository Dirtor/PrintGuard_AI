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


def _last_bounded_number(
    pattern: str,
    text: str,
    minimum: float,
    maximum: float,
    *,
    integer: bool = False,
    minimum_inclusive: bool = True,
    flags: int = re.I,
) -> int | float | None:
    last_value: int | float | None = None
    for match in re.finditer(pattern, text, flags):
        value = float(match.group(1))
        above_minimum = value >= minimum if minimum_inclusive else value > minimum
        if not above_minimum or value > maximum:
            continue
        if integer:
            if not value.is_integer():
                continue
            last_value = int(value)
        else:
            last_value = value
    return last_value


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


def _command_parameter(line: str, letter: str) -> float | None:
    match = re.search(
        rf"(?:^|\s){re.escape(letter)}({NUMBER})(?=\s|$)",
        line,
        re.I,
    )
    return float(match.group(1)) if match else None


def _gcode_before_first_print_extrusion(text: str) -> str:
    """Return commands active when the first positive XY extrusion begins."""
    startup_lines: list[str] = []
    absolute_extrusion = True
    extrusion_position = 0.0

    for raw_line in text.splitlines(keepends=True):
        line = raw_line.split(";", 1)[0]
        if re.match(r"^\s*M82(?:\s|$)", line, re.I):
            absolute_extrusion = True
        elif re.match(r"^\s*M83(?:\s|$)", line, re.I):
            absolute_extrusion = False
        elif re.match(r"^\s*G92(?:\s|$)", line, re.I):
            reset_position = _command_parameter(line, "E")
            if reset_position is not None:
                extrusion_position = reset_position
        elif re.match(r"^\s*G1(?:\s|$)", line, re.I):
            extrusion = _command_parameter(line, "E")
            if extrusion is not None:
                if absolute_extrusion:
                    extrusion_delta = extrusion - extrusion_position
                    extrusion_position = extrusion
                else:
                    extrusion_delta = extrusion
                    extrusion_position += extrusion
                has_xy_move = any(
                    _command_parameter(line, axis) is not None for axis in ("X", "Y")
                )
                if extrusion_delta > 0 and has_xy_move:
                    return "".join(startup_lines)
        startup_lines.append(raw_line)

    return text


def _extrusion_print_speed(text: str) -> int | None:
    speeds = []
    absolute_extrusion = True
    extrusion_position = 0.0

    for raw_line in text.splitlines():
        line = raw_line.split(";", 1)[0]
        if re.match(r"^\s*M82(?:\s|$)", line, re.I):
            absolute_extrusion = True
            continue
        if re.match(r"^\s*M83(?:\s|$)", line, re.I):
            absolute_extrusion = False
            continue
        if re.match(r"^\s*G92(?:\s|$)", line, re.I):
            reset_position = _command_parameter(line, "E")
            if reset_position is not None:
                extrusion_position = reset_position
            continue
        if not re.match(r"^\s*G1(?:\s|$)", line, re.I):
            continue

        extrusion = _command_parameter(line, "E")
        if extrusion is None:
            continue

        if absolute_extrusion:
            extrusion_delta = extrusion - extrusion_position
            extrusion_position = extrusion
        else:
            extrusion_delta = extrusion
            extrusion_position += extrusion

        has_xy_move = any(
            _command_parameter(line, axis) is not None for axis in ("X", "Y")
        )
        feedrate = _command_parameter(line, "F")
        if extrusion_delta <= 0 or not has_xy_move or feedrate is None:
            continue

        speed = feedrate / 60.0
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
    startup_gcode = _gcode_before_first_print_extrusion(text)

    nozzle_temperature = _metadata_number(
        text,
        "nozzle_temperature",
        150,
        300,
        integer=True,
    )
    if nozzle_temperature is None:
        nozzle_temperature = _last_bounded_number(
            rf"\bM10[49]\b[^\n;]*\bS({NUMBER})(?![\d.])",
            startup_gcode,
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
        bed_temperature = _last_bounded_number(
            rf"\bM1[49]0\b[^\n;]*\bS({NUMBER})(?![\d.])",
            startup_gcode,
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
