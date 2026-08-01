import re
from pathlib import Path


def extract_gcode_features(gcode_path: str) -> dict:
    """Parse common slicer parameters from a G-code file."""
    path = Path(gcode_path)
    text = path.read_text(encoding="utf-8", errors="ignore")

    features = {
        "source": "gcode",
        "file_name": path.name,
    }

    nozzle_match = re.search(r";?\s*nozzle_temperature\s*=\s*(\d+)", text, re.I)
    if not nozzle_match:
        nozzle_match = re.search(r"M10[49]\s+S(\d+)", text)
    if nozzle_match:
        features["nozzle_temperature"] = int(nozzle_match.group(1))

    bed_match = re.search(r";?\s*bed_temperature\s*=\s*(\d+)", text, re.I)
    if not bed_match:
        bed_match = re.search(r"M1[49]0\s+S(\d+)", text)
    if bed_match:
        features["bed_temperature"] = int(bed_match.group(1))

    layer_match = re.search(r";?\s*layer_height\s*=\s*([\d.]+)", text, re.I)
    if layer_match:
        features["layer_height"] = float(layer_match.group(1))

    speed_match = re.search(r";?\s*print_speed\s*=\s*(\d+)", text, re.I)
    if speed_match:
        features["print_speed"] = int(speed_match.group(1))
    else:
        feed_matches = [int(v) for v in re.findall(r"G1[^\n]*F(\d+)", text)]
        if feed_matches:
            features["print_speed"] = int(max(feed_matches) / 60)

    infill_match = re.search(r";?\s*infill_density\s*=\s*(\d+)", text, re.I)
    if infill_match:
        features["infill_density"] = int(infill_match.group(1))

    pattern_match = re.search(r";?\s*infill_pattern\s*=\s*([A-Za-z_]+)", text, re.I)
    if pattern_match:
        features["infill_pattern"] = pattern_match.group(1).lower()

    wall_match = re.search(r";?\s*wall_thickness\s*=\s*(\d+)", text, re.I)
    if wall_match:
        features["wall_thickness"] = int(wall_match.group(1))

    fan_match = re.search(r";?\s*fan_speed\s*=\s*(\d+)", text, re.I)
    if fan_match:
        features["fan_speed"] = int(fan_match.group(1))

    material_match = re.search(r";?\s*filament_type\s*=\s*([A-Za-z0-9]+)", text, re.I)
    if material_match:
        features["material"] = material_match.group(1).lower()

    return features
