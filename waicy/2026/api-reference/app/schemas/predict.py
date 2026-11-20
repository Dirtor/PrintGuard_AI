from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from .print_params import PrintParams


class PrinterContext(BaseModel):
    printer_id: Optional[str] = None
    display_name: Optional[str] = None
    build_volume_x: Optional[float] = None
    build_volume_y: Optional[float] = None
    build_volume_z: Optional[float] = None
    supported_materials: List[str] = Field(default_factory=list)
    enclosure: Optional[bool] = None


class PredictRequest(BaseModel):
    file_path: str = Field(..., description="Relative or absolute path returned by /upload/")
    file_name: Optional[str] = None
    print_params: PrintParams = Field(..., description="User-selected slicer and print settings")
    printer_context: Optional[PrinterContext] = None


class MechanicalDetail(BaseModel):
    metric: str
    label: str
    value: Optional[float] = None
    unit: str
    model: str
    r2: Optional[float] = None
    status: Literal["ok", "unavailable"]


class MechanicalSummary(BaseModel):
    confidence: float
    risk_level: Literal["low", "medium", "high"]
    risk_points: List[str]


class GeometryContext(BaseModel):
    specimen_likeness: Literal["high", "medium", "low"]
    extents_mm: Optional[List[float]] = None
    aspect_ratio: Optional[float] = None
    bbox_mm: Optional[List[float]] = None
    triangle_count: Optional[int] = None
    volume_mm3: Optional[float] = None
    volume_reliable: Optional[bool] = None


class MechanicalReport(BaseModel):
    material: str
    summary: MechanicalSummary
    details: List[MechanicalDetail]
    geometry_context: Optional[GeometryContext] = None


class PrintabilityItem(BaseModel):
    code: str
    label: str


class PrintabilitySuccess(BaseModel):
    likelihood: Literal["high", "medium", "low"]
    likelihood_label: str
    estimate_low: int
    estimate_high: int
    confidence: Literal["high", "medium", "low"]
    confidence_label: str


class PrintabilityReport(BaseModel):
    verdict: Literal["print_directly", "modify_then_print", "not_recommended"]
    verdict_label: str
    success: PrintabilitySuccess
    failure_reasons: List[PrintabilityItem] = Field(default_factory=list)
    actions: List[PrintabilityItem] = Field(default_factory=list)


class PredictResponse(BaseModel):
    job_id: str
    status: str
    risk_score: int
    failure_types: List[str]
    failure_categories: List[str] = Field(default_factory=list)
    failure_reasons: List[str]
    recommendations: List[str]
    features: Dict[str, Any]
    model: str
    mechanical: Optional[MechanicalReport] = None
    geometry_context: Optional[GeometryContext] = None
    printability: Optional[PrintabilityReport] = None


class JobResponse(BaseModel):
    job_id: str
    file_path: str
    file_name: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
