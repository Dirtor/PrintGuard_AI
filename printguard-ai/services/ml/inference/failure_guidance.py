from __future__ import annotations

from packages.shared.failure_types import FailureType


def _layer_height_mm(features: dict) -> float:
    layer_height = float(features.get("layer_height", 20.0))
    return layer_height / 100.0 if layer_height > 1.0 else layer_height


def _material_name(features: dict) -> str:
    material = features.get("material", 0)
    if isinstance(material, str):
        return material.strip().lower()
    return "pla" if material == 1 else "abs"


def guidance_for_failure(failure: FailureType, features: dict) -> dict[str, str]:
    """Return a reason and recommendation tailored to the current print context."""
    layer_height = _layer_height_mm(features)
    material = _material_name(features)
    material_label = material.upper()
    bed = int(features.get("bed_temperature", 65))
    nozzle = int(features.get("nozzle_temperature", 220))
    speed = int(features.get("print_speed", 40))
    infill = int(features.get("infill_density", 79))
    fan = int(features.get("fan_speed", 25))
    complexity = str(features.get("complexity", "low")).lower()
    triangle_count = int(features.get("triangle_count", 0))

    if failure == FailureType.POOR_FIRST_LAYER:
        if bed < 50 and material == "pla":
            return {
                "reason": f"Bed temperature ({bed}°C) is low for PLA first-layer bonding.",
                "recommendation": "Raise bed to 55-60°C, clean the surface, and relevel before printing.",
            }
        if bed < 80 and material == "abs":
            return {
                "reason": f"ABS needs a hotter bed; {bed}°C may cause early detachment.",
                "recommendation": "Use 90-100°C bed temperature and an enclosure for ABS.",
            }
        return {
            "reason": "Nozzle or bed temperature may prevent reliable first-layer adhesion.",
            "recommendation": "Verify bed leveling and increase temperatures until the first layer is uniform.",
        }

    if failure == FailureType.ELEPHANTS_FOOT:
        return {
            "reason": f"Hot bed ({bed}°C) with thin layers ({layer_height:.2f} mm) can over-squish the first layers.",
            "recommendation": "Lower bed temperature slightly or add a first-layer horizontal expansion offset in the slicer.",
        }

    if failure == FailureType.SPAGHETTI:
        return {
            "reason": "Early detachment or unstable adhesion can cause the print to collapse mid-job.",
            "recommendation": "Improve first-layer adhesion, use a brim, and reduce speed until layer 3-5.",
        }

    if failure == FailureType.WARPING:
        return {
            "reason": f"{material_label} shrinks as it cools; uneven temperature promotes corner lift.",
            "recommendation": "Use brim/raft, stabilize ambient temperature, and reduce part cooling on ABS.",
        }

    if failure == FailureType.CURLING:
        return {
            "reason": f"High nozzle temperature ({nozzle}°C) with limited cooling can curl sharp corners upward.",
            "recommendation": "Lower nozzle temperature slightly and increase fan speed for small PLA features.",
        }

    if failure == FailureType.DELAMINATION:
        return {
            "reason": f"Layer height {layer_height:.2f} mm and nozzle {nozzle}°C may weaken inter-layer bonding.",
            "recommendation": "Use 0.2 mm layers or lower and increase nozzle temperature by 5-10°C.",
        }

    if failure == FailureType.SKIPPED_LAYERS:
        return {
            "reason": f"High speed ({speed} mm/s) with thick layers ({layer_height:.2f} mm) can skip layers.",
            "recommendation": "Reduce print speed and layer height; check for extruder slipping or partial clogs.",
        }

    if failure == FailureType.UNDER_EXTRUSION:
        return {
            "reason": f"Nozzle {nozzle}°C or speed {speed} mm/s may not deliver enough filament.",
            "recommendation": "Increase nozzle temperature, slow down 10-20%, and calibrate e-steps/flow rate.",
        }

    if failure == FailureType.OVER_EXTRUSION:
        return {
            "reason": f"Nozzle temperature ({nozzle}°C) may be too high for controlled extrusion.",
            "recommendation": "Lower nozzle temperature and reduce flow rate until walls are dimensionally accurate.",
        }

    if failure == FailureType.INCONSISTENT_EXTRUSION:
        return {
            "reason": f"Speed {speed} mm/s combined with layer height {layer_height:.2f} mm stresses extrusion consistency.",
            "recommendation": "Use a stable layer height (0.16-0.24 mm) and tune linear advance / retraction.",
        }

    if failure == FailureType.LAYER_SHIFT:
        return {
            "reason": f"Print speed {speed} mm/s increases vibration and missed step risk.",
            "recommendation": "Lower speed/acceleration and tighten belts, pulleys, and frame screws.",
        }

    if failure == FailureType.RINGING:
        reason = f"High speed ({speed} mm/s) causes ghosting on sharp direction changes."
        if complexity == "high" or triangle_count > 50_000:
            reason += " Complex geometry amplifies visible ringing."
        return {
            "reason": reason,
            "recommendation": "Reduce jerk/acceleration, enable input shaping, or use a lighter print head.",
        }

    if failure == FailureType.DIMENSIONAL_ERROR:
        return {
            "reason": f"Speed {speed} mm/s with {layer_height:.2f} mm layers can reduce dimensional accuracy.",
            "recommendation": "Slow outer walls, calibrate flow, and verify belt tension for consistent positioning.",
        }

    if failure == FailureType.STRINGING:
        return {
            "reason": f"Nozzle {nozzle}°C on {material_label} promotes oozing between travel moves.",
            "recommendation": "Tune retraction distance/speed and lower nozzle temperature in 5°C steps.",
        }

    if failure == FailureType.BLOBS_ZITS:
        return {
            "reason": f"Hot nozzle ({nozzle}°C) at {speed} mm/s can leave surface blobs at layer starts.",
            "recommendation": "Enable coasting/wipe, reduce outer-wall speed, and tune retraction.",
        }

    if failure == FailureType.PILLOWING:
        return {
            "reason": f"Low infill ({infill}%) leaves top surfaces unsupported between sparse infill lines.",
            "recommendation": "Increase infill to 20-25%+, add top solid layers, or reduce top layer speed.",
        }

    if failure == FailureType.POOR_TOP_SURFACE:
        return {
            "reason": f"Infill {infill}% may not provide enough support for smooth top surfaces.",
            "recommendation": "Increase top solid layers and infill density; use monotonic top surface pattern.",
        }

    if failure == FailureType.POOR_BRIDGING:
        reason = f"Infill {infill}% and speed {speed} mm/s may produce weak bridges."
        if complexity == "high":
            reason += " High mesh complexity often includes long unsupported spans."
        return {
            "reason": reason,
            "recommendation": "Enable bridging settings, slow bridge speed, and increase infill where possible.",
        }

    if failure == FailureType.SUPPORT_FAILURE:
        reason = f"Low infill ({infill}%) reduces internal support for overhangs."
        if complexity == "high" or triangle_count > 80_000:
            reason += " Complex models typically need dedicated support structures."
        return {
            "reason": reason,
            "recommendation": "Enable tree/standard supports, increase support density, and orient the model to minimize overhangs.",
        }

    if failure == FailureType.OVERHANG_SAG:
        return {
            "reason": f"Thick layers ({layer_height:.2f} mm) and speed {speed} mm/s worsen overhang droop.",
            "recommendation": "Use thinner layers, slow outer walls, and add supports for angles above 45°.",
        }

    if failure == FailureType.NOZZLE_CLOG:
        return {
            "reason": f"Nozzle temperature ({nozzle}°C) may be too low for reliable flow, risking partial clogs.",
            "recommendation": "Increase temperature, perform a cold pull, and verify filament diameter quality.",
        }

    if failure == FailureType.FILAMENT_GRIND:
        return {
            "reason": f"Very high print speed ({speed} mm/s) can cause extruder gear grinding.",
            "recommendation": "Reduce speed, check extruder tension, and ensure unobstructed filament path.",
        }

    if failure == FailureType.FIRST_LAYER:
        return guidance_for_failure(FailureType.POOR_FIRST_LAYER, features)

    if failure == FailureType.SUPPORT_COLLAPSE:
        return guidance_for_failure(FailureType.SUPPORT_FAILURE, features)

    return {
        "reason": "Print parameters indicate elevated risk for this failure mode.",
        "recommendation": "Review slicer settings and run a small test print before a long job.",
    }
