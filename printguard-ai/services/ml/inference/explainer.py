from __future__ import annotations

def explain_prediction(prediction: dict, features: dict | None = None) -> dict:
    """Generate human-readable reasons and recommendations from model output."""
    features = features or prediction.get("features", {})
    layer_height = features.get("layer_height", 20.0)
    if layer_height > 1:
        layer_height /= 100.0

    material_code = features.get("material", 0)
    material = "PLA" if material_code == 1 else "ABS"
    nozzle = features.get("nozzle_temperature", 220)
    bed = features.get("bed_temperature", 65)
    speed = features.get("print_speed", 40)
    infill = features.get("infill_density", 79)

    reasons: list[str] = []
    recommendations: list[str] = []

    if infill < 20:
        reasons.append("Low infill density may reduce support stability on overhangs.")
        recommendations.append("Increase infill density to 20-30% for better structural support.")
    elif infill < 35:
        reasons.append("Moderate infill density may still be insufficient for complex overhangs.")
        recommendations.append("Consider raising infill density to reduce support collapse risk.")

    if speed > 80:
        reasons.append("High print speed increases vibration and layer shift risk.")
        recommendations.append("Reduce print speed by 10-20% to improve layer adhesion.")
    elif speed > 60:
        reasons.append("Moderately high print speed can reduce detail quality and stability.")
        recommendations.append("Try lowering print speed slightly for critical sections.")

    if bed < 50 and material == "PLA":
        reasons.append("PLA with a bed temperature below 50°C may have poor first-layer adhesion.")
        recommendations.append("Raise bed temperature to 55-60°C for PLA first-layer bonding.")

    if layer_height > 0.28:
        reasons.append("Thicker layer heights reduce inter-layer bonding area.")
        recommendations.append("Use a layer height of 0.2 mm or lower for stronger layer adhesion.")

    if nozzle < 180:
        reasons.append("Nozzle temperature below 180°C may cause under-extrusion.")
        recommendations.append("Increase nozzle temperature gradually until extrusion is consistent.")

    if material == "ABS":
        reasons.append("ABS is sensitive to temperature changes and may warp without enclosure.")
        recommendations.append("Use an enclosure and stable ambient temperature when printing ABS.")

    risk_score = prediction.get("risk_score", 0)
    if not reasons:
        if risk_score >= 70:
            reasons.append("Multiple print parameters indicate elevated failure risk.")
            recommendations.append("Review temperatures, speed, and support settings before printing.")
        else:
            reasons.append("Current parameters look balanced; verify overhangs and thin sections manually.")
            recommendations.append("Run a small test print before committing to a long job.")

    if not recommendations:
        recommendations.append("Monitor the first layer closely and adjust settings if adhesion looks weak.")

    return {
        "failure_reasons": reasons,
        "recommendations": recommendations,
    }
