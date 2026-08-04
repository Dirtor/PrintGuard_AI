from __future__ import annotations

from services.api.ml.constants import METRIC_LABELS


def build_summary(material: str, details: list[dict], meta: dict) -> dict:
    points: list[str] = []
    clipped_r2s: list[float] = []
    for row in details:
        if row.get("status") != "ok":
            continue
        metric = row["metric"]
        clipped_r2s.append(max(0.0, min(1.0, float(row.get("r2") or 0.0))))
        ref = (meta.get(metric) or {}).get("reference") or {}
        low = ref.get("low")
        if low is not None and row["value"] is not None and float(row["value"]) < float(low):
            label = METRIC_LABELS.get(metric, metric)
            points.append(f"{label} below typical {material.upper()} range")

    points = points[:3]
    if len(points) >= 3:
        level = "high"
    elif points:
        level = "medium"
    else:
        level = "low"

    confidence = sum(clipped_r2s) / len(clipped_r2s) if clipped_r2s else 0.0
    evidence_quality = "limited" if any(score > 0.0 for score in clipped_r2s) else "insufficient"
    return {
        "confidence": round(confidence, 3),
        "evidence_quality": evidence_quality,
        "risk_level": level,
        "risk_points": points,
    }
