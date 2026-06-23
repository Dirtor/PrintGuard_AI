from __future__ import annotations

from services.ml.inference.failure_inference import analyze_failures


def explain_prediction(prediction: dict, features: dict | None = None) -> dict:
    """Generate human-readable reasons and recommendations from failure analysis."""
    features = features or prediction.get("features", {})
    risk_score = prediction.get("risk_score", 0)

    analysis = prediction.get("failure_analysis")
    if not analysis:
        analysis = analyze_failures(features, risk_score)

    reasons: list[str] = []
    recommendations: list[str] = []

    for item in analysis:
        reason = item.get("reason", "")
        recommendation = item.get("recommendation", "")
        if reason and reason not in reasons:
            reasons.append(reason)
        if recommendation and recommendation not in recommendations:
            recommendations.append(recommendation)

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
        "failure_analysis": analysis,
        "failure_reasons": reasons,
        "recommendations": recommendations,
    }
