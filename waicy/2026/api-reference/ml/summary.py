from __future__ import annotations

from services.api.ml.constants import METRIC_LABELS


def build_summary(material: str, details: list[dict], meta: dict) -> dict:
    points: list[str] = []
    r2s: list[float] = []
    for row in details:
        if row.get("status") != "ok":
            continue
        metric = row["metric"]
        r2s.append(float(row.get("r2") or 0.0))
        ref = (meta.get(metric) or {}).get("reference") or {}
        low = ref.get("low")
        if low is not None and row["value"] is not None and float(row["value"]) < float(low):
            label = METRIC_LABELS.get(metric, metric)
            points.append(f"{label} below typical {material.upper()} range")
    points = points[:3]
    if len(points) >= 3:
        level = "high"
    elif len(points) == 2:
        level = "medium"
    elif len(points) == 1:
        level = "medium"
    else:
        level = "low"
    mean_r2 = sum(r2s) / len(r2s) if r2s else 0.0
    confidence = min(1.0, mean_r2) if mean_r2 > 0 else 0.5
    return {
        "confidence": round(confidence, 3),
        "risk_level": level,
        "risk_points": points,
    }
