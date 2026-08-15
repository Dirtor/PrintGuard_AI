"""Printer profile catalog + PrintParams resolver."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from services.api.app.schemas.print_params import PrintParams

DEFAULT_CATALOG = (
    Path(__file__).resolve().parents[4] / "data" / "printers" / "profiles.json"
)

ANALYSIS_MATERIALS = frozenset({"pla", "abs", "petg"})


class PrinterNotFoundError(KeyError):
    pass


class MaterialNotSupportedError(ValueError):
    """Reserved for hard-invalid materials outside the analysis enum."""


@dataclass
class ResolveResult:
    print_params: PrintParams
    warnings: list[str] = field(default_factory=list)
    material_recommended: bool = True


@lru_cache(maxsize=1)
def load_catalog(path: str | None = None) -> dict[str, Any]:
    catalog_path = Path(path) if path else DEFAULT_CATALOG
    return json.loads(catalog_path.read_text())


def list_printers(path: str | None = None) -> list[dict[str, Any]]:
    catalog = load_catalog(path)
    return list(catalog.get("printers") or [])


def get_printer(printer_id: str, path: str | None = None) -> dict[str, Any]:
    for row in list_printers(path):
        if row.get("id") == printer_id:
            return row
    raise PrinterNotFoundError(printer_id)


def _clamp_int(value: float, low: int, high: int) -> int:
    return int(max(low, min(high, round(value))))


def resolve_print_params(
    printer_id: str,
    material: str,
    path: str | None = None,
) -> ResolveResult:
    """Build analysis PrintParams from machine archive + material choice.

    Materials outside the printer's recommended list still resolve, with warnings.
    """
    material = material.strip().lower()
    if material not in ANALYSIS_MATERIALS:
        raise MaterialNotSupportedError(
            f"Material '{material}' is outside analysis enum {sorted(ANALYSIS_MATERIALS)}"
        )

    catalog = load_catalog(path)
    printer = get_printer(printer_id, path)
    supported = [m.lower() for m in (printer.get("supported_materials") or [])]
    warnings: list[str] = []
    recommended = material in supported

    if not recommended:
        warnings.append(
            f"{material.upper()} is not in the manufacturer's recommended list for "
            f"{printer.get('brand')} {printer.get('model')} "
            f"(recommended: {', '.join(m.upper() for m in supported) or 'none'}). "
            "Printability risk is higher; parameters are still generated for analysis."
        )

    if material == "abs" and not printer.get("enclosure"):
        warnings.append(
            "Open-frame printer without enclosure: ABS is prone to warping and cracking; "
            "consider an enclosure or a different material."
        )

    presets = (catalog.get("material_presets") or {}).get(material) or {}
    task = catalog.get("task_defaults") or {}

    layer_height = float(
        printer.get("recommended_layer_height")
        or task.get("layer_height")
        or 0.2
    )
    nozzle = float(printer.get("nozzle_diameter") or 0.4)
    layer_height = min(layer_height, round(nozzle * 0.8, 3))
    layer_height = max(0.08, min(1.0, layer_height))

    speed = int(
        printer.get("recommended_print_speed")
        or max(1, int((printer.get("max_print_speed") or 50) * 0.5))
    )
    speed = _clamp_int(speed, 1, min(200, int(printer.get("max_print_speed") or 200)))

    nozzle_t = int(presets.get("nozzle_temperature") or 210)
    bed_t = int(presets.get("bed_temperature") or 60)
    fan = int(presets.get("fan_speed") or 100)

    nozzle_t = _clamp_int(
        nozzle_t,
        int(printer.get("min_nozzle_temperature") or 150),
        int(printer.get("max_nozzle_temperature") or 300),
    )
    bed_t = _clamp_int(
        bed_t,
        int(printer.get("min_bed_temperature") or 0),
        int(printer.get("max_bed_temperature") or 150),
    )

    if not printer.get("part_cooling_fan", True):
        fan = 0
    elif material == "abs":
        fan = min(fan, 20)
    fan = _clamp_int(fan, 0, 100)

    params = PrintParams(
        layer_height=layer_height,
        wall_thickness=int(task.get("wall_thickness") or 2),
        infill_density=int(task.get("infill_density") or 20),
        infill_pattern=str(task.get("infill_pattern") or "grid"),
        nozzle_temperature=nozzle_t,
        bed_temperature=bed_t,
        print_speed=speed,
        material=material,  # type: ignore[arg-type]
        fan_speed=fan,
    )
    return ResolveResult(
        print_params=params,
        warnings=warnings,
        material_recommended=recommended,
    )


def printer_summary(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "brand": row.get("brand"),
        "manufacturer": row.get("manufacturer"),
        "model": row.get("model"),
        "series": row.get("series"),
        "display_name": f"{row.get('brand')} {row.get('model')}".strip(),
        "build_volume_x": row.get("build_volume_x"),
        "build_volume_y": row.get("build_volume_y"),
        "build_volume_z": row.get("build_volume_z"),
        "supported_materials": row.get("supported_materials"),
        "enclosure": row.get("enclosure"),
        "recommended_print_speed": row.get("recommended_print_speed"),
        "verified": row.get("verified", False),
    }
