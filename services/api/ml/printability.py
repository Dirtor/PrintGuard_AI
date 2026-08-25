"""File-first printability verdict: four user questions, not a single score."""

from __future__ import annotations

from typing import Any, Iterable

THIN_WALL_MM = 1.2
SMALL_CONTACT_MM2 = 100.0
TALL_SLENDERNESS = 5.0
OVERHANG_RATIO_FLAG = 0.08
FIT_MARGIN_MM = 1.0

VERDICT_LABELS = {
    "print_directly": "建议直接打印",
    "modify_then_print": "建议修改后打印",
    "not_recommended": "当前配置不建议打印",
}

LIKELIHOOD_LABELS = {
    "high": "文件级成功可能性较高",
    "medium": "文件级成功可能性中等",
    "low": "文件级成功可能性较低",
}

CONFIDENCE_LABELS = {
    "high": "高",
    "medium": "中等",
    "low": "低",
}

REASON_LABELS = {
    "small_bed_contact": "底部接触面积太小",
    "large_overhang": "某处悬垂过大",
    "thin_wall": "模型存在薄壁",
    "printer_too_small": "当前打印机尺寸不足",
    "material_mismatch": "材料与机器结构不匹配",
}

ACTION_LABELS = {
    "add_brim": "增加Brim",
    "enable_supports": "开启支撑",
    "reorient": "改变摆放方向",
    "slow_first_layer": "降低首层速度",
    "switch_printer_or_material": "换用更合适的打印机或材料",
}

REASON_ORDER = (
    "small_bed_contact",
    "large_overhang",
    "thin_wall",
    "printer_too_small",
    "material_mismatch",
)
ACTION_ORDER = (
    "add_brim",
    "enable_supports",
    "reorient",
    "slow_first_layer",
    "switch_printer_or_material",
)

SUCCESS_BANDS = {
    "high": (80, 90),
    "medium": (55, 75),
    "low": (20, 40),
}


def analyze_printability(
    geometry: dict | None,
    *,
    material: str,
    printer: dict | None = None,
) -> dict[str, Any]:
    geometry = geometry or {}
    printer = printer or {}
    material = str(material or "").strip().lower()

    reason_codes: set[str] = set()
    action_codes: set[str] = set()
    score = 0
    needs_reorient = False

    bbox = geometry.get("bbox_mm")
    dx = dy = dz = None
    if isinstance(bbox, (list, tuple)) and len(bbox) == 6:
        dx = float(bbox[3]) - float(bbox[0])
        dy = float(bbox[4]) - float(bbox[1])
        dz = float(bbox[5]) - float(bbox[2])

    contact = geometry.get("bed_contact_mm2")
    if contact is None and dx is not None:
        contact = abs(dx * dy)
    if contact is not None:
        contact = float(contact)

    overhang = float(geometry.get("overhang_ratio") or 0.0)
    min_extent = geometry.get("min_extent_mm")
    extents = geometry.get("extents_mm")
    if min_extent is None and isinstance(extents, (list, tuple)) and extents:
        min_extent = float(extents[-1])
    elif min_extent is not None:
        min_extent = float(min_extent)

    vx = printer.get("build_volume_x")
    vy = printer.get("build_volume_y")
    vz = printer.get("build_volume_z")
    if dx is not None and _has_volume(vx, vy, vz):
        fits_now = _fits_orientation(dx, dy, dz, vx, vy, vz)
        fits_any = _fits_any_orientation(dx, dy, dz, vx, vy, vz)
        if not fits_any:
            reason_codes.add("printer_too_small")
            action_codes.add("switch_printer_or_material")
            score += 3
        elif not fits_now:
            needs_reorient = True
            action_codes.add("reorient")
            score += 1

    if contact is not None:
        height = abs(dz) if dz is not None else 0.0
        slender = height / (contact ** 0.5) if contact > 0 else float("inf")
        if contact < SMALL_CONTACT_MM2 or (
            contact < 400.0 and slender >= TALL_SLENDERNESS
        ):
            reason_codes.add("small_bed_contact")
            action_codes.update(("add_brim", "slow_first_layer"))
            score += 1

    if overhang >= OVERHANG_RATIO_FLAG:
        reason_codes.add("large_overhang")
        action_codes.add("enable_supports")
        score += 1

    if min_extent is not None and min_extent < THIN_WALL_MM:
        reason_codes.add("thin_wall")
        action_codes.add("reorient")
        score += 1

    if _material_mismatch(material, printer):
        reason_codes.add("material_mismatch")
        action_codes.add("switch_printer_or_material")
        score += 2

    if score >= 3:
        verdict = "not_recommended"
        likelihood = "low"
    elif score >= 1 or needs_reorient:
        verdict = "modify_then_print"
        likelihood = "medium"
    else:
        verdict = "print_directly"
        likelihood = "high"

    estimate_low, estimate_high = SUCCESS_BANDS[likelihood]
    confidence = _confidence(geometry)

    return {
        "verdict": verdict,
        "verdict_label": VERDICT_LABELS[verdict],
        "success": {
            "likelihood": likelihood,
            "likelihood_label": LIKELIHOOD_LABELS[likelihood],
            "estimate_low": estimate_low,
            "estimate_high": estimate_high,
            "confidence": confidence,
            "confidence_label": CONFIDENCE_LABELS[confidence],
        },
        "failure_reasons": _labeled(REASON_ORDER, reason_codes, REASON_LABELS),
        "actions": _labeled(ACTION_ORDER, action_codes, ACTION_LABELS),
    }


VERDICT_TOP_LEVEL = {
    "print_directly": ("Low Risk", 25),
    "modify_then_print": ("Medium Risk", 55),
    "not_recommended": ("High Risk", 85),
}


def attach_printability(
    result: dict,
    print_params: dict,
    printer_context: dict | None = None,
) -> dict:
    """Printability owns top-level status / failures; mechanical stays nested."""
    geometry = result.get("extracted_features") or result.get("features") or {}
    report = analyze_printability(
        geometry,
        material=str(print_params.get("material") or ""),
        printer=printer_context,
    )
    reason_labels = [item["label"] for item in report["failure_reasons"]]
    action_labels = [item["label"] for item in report["actions"]]
    status, risk_score = VERDICT_TOP_LEVEL[report["verdict"]]
    return {
        **result,
        "printability": report,
        "status": status,
        "risk_score": risk_score,
        "failure_types": reason_labels,
        "failure_categories": [],
        "failure_reasons": reason_labels,
        "recommendations": action_labels,
    }


def _has_volume(vx: Any, vy: Any, vz: Any) -> bool:
    return vx is not None and vy is not None and vz is not None


def _fits_orientation(
    dx: float, dy: float, dz: float, vx: Any, vy: Any, vz: Any
) -> bool:
    return (
        abs(dx) <= float(vx) - FIT_MARGIN_MM
        and abs(dy) <= float(vy) - FIT_MARGIN_MM
        and abs(dz) <= float(vz) - FIT_MARGIN_MM
    )


def _fits_any_orientation(
    dx: float, dy: float, dz: float, vx: Any, vy: Any, vz: Any
) -> bool:
    part = sorted((abs(dx), abs(dy), abs(dz)))
    bed = sorted((float(vx), float(vy), float(vz)))
    return all(p <= b - FIT_MARGIN_MM for p, b in zip(part, bed))


def _material_mismatch(material: str, printer: dict) -> bool:
    supported = [
        str(item).strip().lower()
        for item in (printer.get("supported_materials") or [])
        if str(item).strip()
    ]
    if supported and material not in supported:
        return True
    if material == "abs" and printer.get("enclosure") is False:
        return True
    return False


def _confidence(geometry: dict) -> str:
    bbox = geometry.get("bbox_mm")
    if not (isinstance(bbox, (list, tuple)) and len(bbox) == 6):
        return "low"
    triangles = int(geometry.get("triangle_count") or 0)
    if geometry.get("volume_reliable") and triangles >= 100:
        return "high"
    return "medium"


def _labeled(
    order: Iterable[str], codes: set[str], labels: dict[str, str]
) -> list[dict[str, str]]:
    return [{"code": code, "label": labels[code]} for code in order if code in codes]
