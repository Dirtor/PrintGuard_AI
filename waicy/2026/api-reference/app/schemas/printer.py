from __future__ import annotations

from typing import Any, List, Literal, Optional

from pydantic import BaseModel, Field

from .print_params import PrintParams


class PrinterSummary(BaseModel):
    id: str
    brand: Optional[str] = None
    manufacturer: Optional[str] = None
    model: Optional[str] = None
    series: Optional[str] = None
    display_name: str
    build_volume_x: Optional[float] = None
    build_volume_y: Optional[float] = None
    build_volume_z: Optional[float] = None
    supported_materials: List[str] = Field(default_factory=list)
    enclosure: Optional[bool] = None
    recommended_print_speed: Optional[int] = None
    verified: bool = False


class ResolvePrintParamsRequest(BaseModel):
    printer_id: str
    material: Literal["pla", "abs", "petg"]


class ResolvePrintParamsResponse(BaseModel):
    printer_id: str
    material: str
    print_params: PrintParams
    printer: dict[str, Any]
    warnings: List[str] = Field(default_factory=list)
    material_recommended: bool = True
