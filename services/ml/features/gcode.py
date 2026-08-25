"""G-code feature extraction: slice settings win; uploads use slicer-comment dialects."""

from __future__ import annotations

import json
import re
from pathlib import Path
from statistics import median

from services.ml.features.common import FEATURE_COLUMNS

HEAD_CHARS = 256 * 1024
TAIL_CHARS = 256 * 1024

_WORD_RE = re.compile(r"([A-Za-z])\s*([+-]?(?:\d+\.?\d*|\.\d+))")
_KV_RE = re.compile(r"^;\s*([A-Za-z0-9_]+)\s*=\s*(.+?)\s*$")
_CURA_SETTING_RE = re.compile(r";SETTING_3\s*(.*)")
_M104_RE = re.compile(r"M10[49]\s+S(\d+)", re.I)
_M140_RE = re.compile(r"M1[49]0\s+S(\d+)", re.I)

_PATTERN_MAP = {
    "grid": "grid",
    "honeycomb": "honeycomb",
    "combs": "honeycomb",
    "triangle": "honeycomb",
    "triangles": "honeycomb",
    "lateral": "grid",
    "rectilinear": "grid",
    "lines": "grid",
    "zigzag": "grid",
}

_PRUSA_BLOCK_START = "prusaslicer_config = begin"
_PRUSA_BLOCK_END = "prusaslicer_config = end"
_BAMBU_BLOCK_START = "CONFIG_BLOCK_START"
_BAMBU_BLOCK_END = "CONFIG_BLOCK_END"


def extract_gcode_features(
    gcode_path: str,
    slice_settings: dict | None = None,
) -> dict:
    """Parse slicer settings from an uploaded G-code, or trust our own slice config."""
    path = Path(gcode_path)
    head, tail = _read_head_tail(path)
    probe = head + "\n" + tail
    family = _detect_slicer(probe)

    features: dict = {
        "source": "gcode",
        "file_name": path.name,
        "slicer_family": family,
    }

    if slice_settings:
        features["param_source"] = "slice_settings"
        for key in FEATURE_COLUMNS:
            value = slice_settings.get(key)
            if value is not None:
                features[key] = value
        return features

    features["param_source"] = "gcode_metadata"
    config = _parse_slicer_config(probe, family)
    features.update(_config_to_features(config, family))

    if "nozzle_temperature" not in features:
        match = _M104_RE.search(probe)
        if match:
            features["nozzle_temperature"] = int(match.group(1))
    if "bed_temperature" not in features:
        match = _M140_RE.search(probe)
        if match:
            features["bed_temperature"] = int(match.group(1))

    if "print_speed" not in features:
        speed = _extrusion_median_speed_mm_s(path)
        if speed is not None:
            features["print_speed"] = speed

    return features


def _read_head_tail(path: Path) -> tuple[str, str]:
    data = path.read_bytes()
    if len(data) <= HEAD_CHARS + TAIL_CHARS:
        text = data.decode("utf-8", errors="ignore")
        return text, ""
    head = data[:HEAD_CHARS].decode("utf-8", errors="ignore")
    tail = data[-TAIL_CHARS:].decode("utf-8", errors="ignore")
    return head, tail


def _detect_slicer(text: str) -> str:
    lower = text[:16000].lower()
    if "bambustudio" in lower or "bambu studio" in lower:
        return "bambu"
    if "orcaslicer" in lower:
        return "orca"
    if "prusaslicer" in lower or "superslicer" in lower or "slic3r" in lower:
        return "prusa"
    if "cura_steamengine" in lower:
        return "cura"
    return "unknown"


def _parse_slicer_config(text: str, family: str) -> dict:
    if family == "cura":
        parsed = _parse_cura_settings(text)
        if parsed:
            return parsed
    block = _extract_named_block(text, _PRUSA_BLOCK_START, _PRUSA_BLOCK_END)
    if not block:
        block = _extract_named_block(text, _BAMBU_BLOCK_START, _BAMBU_BLOCK_END)
    source = block or text
    return _parse_comment_kv(source)


def _extract_named_block(text: str, start: str, end: str) -> str:
    pattern = re.compile(
        re.escape(start) + r"(.*?)" + re.escape(end),
        flags=re.IGNORECASE | re.DOTALL,
    )
    match = pattern.search(text)
    return match.group(1) if match else ""


def _parse_comment_kv(text: str) -> dict:
    values: dict[str, str] = {}
    for line in text.splitlines():
        match = _KV_RE.match(line.strip())
        if match:
            values[match.group(1).lower()] = match.group(2).strip()
    return values


def _parse_cura_settings(text: str) -> dict:
    chunks = _CURA_SETTING_RE.findall(text)
    if not chunks:
        return {}
    blob = "".join(part.strip() for part in chunks)
    try:
        parsed = json.loads(blob)
    except json.JSONDecodeError:
        return {}
    return {str(k).lower(): v for k, v in parsed.items()} if isinstance(parsed, dict) else {}


def _config_to_features(config: dict, family: str) -> dict:
    out: dict = {}

    layer = _first_number(config, ("layer_height",))
    if layer is not None:
        out["layer_height"] = layer

    density = _first_number(config, ("fill_density", "infill_sparse_density", "infill_density"))
    if density is not None:
        out["infill_density"] = int(round(density))

    raw_pattern = _first_string(config, ("fill_pattern", "infill_pattern"))
    if raw_pattern:
        mapped, unmapped = _map_pattern(raw_pattern)
        out["infill_pattern"] = mapped
        out["pattern_unmapped"] = unmapped

    wall = _wall_thickness_mm(config)
    if wall is not None:
        out["wall_thickness"] = wall

    perimeters = _first_number(config, ("perimeters", "wall_loops", "walls", "wall_line_count"))
    if perimeters is not None:
        out["perimeters"] = int(round(perimeters))

    nozzle = _first_number(
        config, ("temperature", "nozzle_temperature", "material_print_temperature")
    )
    if nozzle is not None:
        out["nozzle_temperature"] = int(round(nozzle))

    bed = _first_number(config, ("bed_temperature", "material_bed_temperature"))
    if bed is not None:
        out["bed_temperature"] = int(round(bed))

    speed = _first_speed_mm_s(
        config,
        (
            "perimeter_speed",
            "external_perimeter_speed",
            "outer_wall_speed",
            "speed_print",
            "print_speed",
        ),
    )
    if speed is not None:
        out["print_speed"] = speed

    fan = _first_number(
        config, ("max_fan_speed", "fan_max_speed", "cool_fan_speed", "fan_speed")
    )
    if fan is not None:
        out["fan_speed"] = _fan_percent(fan)

    material = _first_string(config, ("filament_type", "material", "material_type"))
    if material:
        mapped_material = _map_material(material)
        if mapped_material:
            out["material"] = mapped_material

    if family:
        out.setdefault("slicer_family", family)
    return out


def _wall_thickness_mm(config: dict) -> int | None:
    explicit = _first_number(config, ("wall_thickness",))
    if explicit is not None:
        return max(1, int(round(explicit)))

    loops = _first_number(config, ("perimeters", "wall_loops", "walls", "wall_line_count"))
    if loops is None:
        return None
    width = _first_number(config, ("extrusion_width", "line_width", "wall_line_width"))
    if width is None or width <= 0:
        width = _first_number(config, ("nozzle_diameter",))
    if width is None or width <= 0:
        return None
    return max(1, int(round(loops * width)))


def _map_pattern(raw: str) -> tuple[str, bool]:
    key = raw.strip().lower()
    if key in _PATTERN_MAP:
        return _PATTERN_MAP[key], False
    return "grid", True


def _map_material(raw: str) -> str | None:
    token = re.split(r"[,;\s]", raw.strip().lower(), maxsplit=1)[0]
    if token in {"pla", "abs", "petg"}:
        return token
    return None


def _fan_percent(value: float) -> int:
    if value > 100:
        return int(round(value * 100.0 / 255.0))
    return int(round(value))


def _first_string(config: dict, keys: tuple[str, ...]) -> str | None:
    for key in keys:
        if key not in config:
            continue
        value = config[key]
        if value is None:
            continue
        text = str(value).strip().strip('"')
        if text:
            return text
    return None


def _first_number(config: dict, keys: tuple[str, ...]) -> float | None:
    for key in keys:
        if key not in config:
            continue
        parsed = _to_number(config[key])
        if parsed is not None:
            return parsed
    return None


def _first_speed_mm_s(config: dict, keys: tuple[str, ...]) -> int | None:
    for key in keys:
        if key not in config:
            continue
        raw = config[key]
        if isinstance(raw, str) and "%" in raw:
            continue
        parsed = _to_number(raw)
        if parsed is not None and parsed > 0:
            return int(round(parsed))
    return None


def _to_number(value) -> float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    text = str(value).strip().strip('"')
    if text.endswith("%"):
        text = text[:-1]
    try:
        return float(text)
    except ValueError:
        return None


def _extrusion_median_speed_mm_s(path: Path) -> int | None:
    speeds: list[float] = []
    feed: float | None = None
    e_pos = 0.0
    x_pos: float | None = None
    y_pos: float | None = None
    relative_e = False

    with path.open("r", encoding="utf-8", errors="ignore") as handle:
        for raw in handle:
            code = raw.split(";", 1)[0].strip()
            if not code:
                continue
            upper = code.upper()
            if upper.startswith("M83"):
                relative_e = True
                continue
            if upper.startswith("M82"):
                relative_e = False
                continue
            cmd = re.match(r"G(\d+)", upper)
            if not cmd or int(cmd.group(1)) not in (0, 1):
                continue

            words = {m.group(1).upper(): float(m.group(2)) for m in _WORD_RE.finditer(upper)}
            if "F" in words:
                feed = words["F"]

            extruded = False
            if "E" in words:
                new_e = words["E"]
                if relative_e:
                    extruded = new_e > 1e-9
                    e_pos += new_e
                else:
                    extruded = new_e > e_pos + 1e-9
                    e_pos = new_e

            new_x = words.get("X", x_pos)
            new_y = words.get("Y", y_pos)
            moved_xy = False
            if "X" in words or "Y" in words:
                if x_pos is None or y_pos is None:
                    moved_xy = True
                else:
                    moved_xy = new_x != x_pos or new_y != y_pos

            if extruded and moved_xy and feed:
                speeds.append(feed / 60.0)

            if "X" in words:
                x_pos = words["X"]
            if "Y" in words:
                y_pos = words["Y"]

    if not speeds:
        return None
    return int(round(median(speeds)))
