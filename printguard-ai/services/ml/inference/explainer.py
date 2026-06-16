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
    fan = features.get("fan_speed", 25)
    failure_types = prediction.get("failure_types", [])

    reasons: list[str] = []
    recommendations: list[str] = []

    def has_keyword(*keywords: str) -> bool:
        joined = " ".join(failure_types).lower()
        return any(keyword.lower() in joined for keyword in keywords)

    if has_keyword("first layer", "adhesion", "elephant", "spaghetti"):
        if bed < 50 and material == "PLA":
            reasons.append("Bed temperature may be too low for reliable first-layer adhesion.")
            recommendations.append("Raise bed temperature to 55-60°C and relevel before printing PLA.")
        elif bed < 80 and material == "ABS":
            reasons.append("ABS typically needs a hotter bed to prevent early detachment.")
            recommendations.append("Use 90-100°C bed temperature and an enclosure for ABS.")
        if nozzle < 180:
            reasons.append("Nozzle temperature is low enough to cause poor material flow at the first layer.")
            recommendations.append("Increase nozzle temperature until extrusion is smooth and consistent.")

    if has_keyword("warping", "curling", "thermal"):
        reasons.append(f"{material} is sensitive to uneven cooling and thermal contraction.")
        recommendations.append("Maintain stable ambient temperature; use brim and avoid excessive part cooling on ABS.")

    if has_keyword("delamination", "skipped", "layer separation"):
        if layer_height > 0.28:
            reasons.append("Thick layers reduce inter-layer contact area and bond strength.")
            recommendations.append("Use 0.2 mm layer height or lower to improve layer adhesion.")
        if nozzle < 200:
            recommendations.append("Increase nozzle temperature by 5-10°C to improve layer bonding.")

    if has_keyword("under-extrusion", "over-extrusion", "inconsistent"):
        if nozzle < 180:
            reasons.append("Nozzle temperature below 180°C may cause under-extrusion.")
            recommendations.append("Increase nozzle temperature gradually until extrusion is consistent.")
        if speed > 80:
            reasons.append("High print speed can outpace reliable extrusion.")
            recommendations.append("Reduce print speed by 10-20% if gaps or weak walls appear.")

    if has_keyword("layer shift", "ringing", "dimensional"):
        if speed > 70:
            reasons.append("High print speed increases vibration and layer shift risk.")
            recommendations.append("Lower print speed and ensure belts and frame are tight.")
        if speed > 85:
            recommendations.append("Reduce acceleration/jerk or enable input shaping if ringing appears near sharp corners.")

    if has_keyword("stringing", "blobs", "pillowing", "top surface"):
        if nozzle > 230 and material == "PLA":
            reasons.append("High nozzle temperature on PLA increases oozing and stringing.")
            recommendations.append("Lower nozzle temperature slightly and tune retraction settings.")
        if infill < 25:
            reasons.append("Low infill makes top surfaces and overhangs harder to support.")
            recommendations.append("Increase infill to at least 20-25% or add more top solid layers.")

    if has_keyword("bridging", "support", "overhang"):
        if infill < 20:
            reasons.append("Low infill density may reduce support stability on overhangs.")
            recommendations.append("Increase infill density to 20-30% for better structural support.")
        elif infill < 35:
            reasons.append("Moderate infill density may still be insufficient for complex overhangs.")
            recommendations.append("Consider raising infill density or enabling supports for steep overhangs.")

    if has_keyword("clog", "grinding"):
        if speed > 100:
            reasons.append("Very high print speed can cause filament grinding at the extruder gears.")
            recommendations.append("Reduce speed and verify extruder tension and filament path.")
        recommendations.append("Check for partial nozzle clogs if extrusion becomes intermittent.")

    if fan > 80 and material == "ABS":
        reasons.append("High part cooling fan on ABS promotes warping and layer cracking.")
        recommendations.append("Reduce fan speed to 0-20% for ABS prints.")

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

    # Deduplicate while preserving order
    reasons = list(dict.fromkeys(reasons))
    recommendations = list(dict.fromkeys(recommendations))

    return {
        "failure_reasons": reasons,
        "recommendations": recommendations,
    }
