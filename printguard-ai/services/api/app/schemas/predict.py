from __future__ import annotations

from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field

from .print_params import PrintParamOverrides


class PredictRequest(BaseModel):
    file_path: str = Field(..., description="Relative or absolute path returned by /upload/")
    file_name: Optional[str] = None
    print_params: Optional[PrintParamOverrides] = Field(
        None,
        description="Optional user-selected slicer and print settings",
    )


class FailureAnalysisItem(BaseModel):
    type: str
    type_id: str
    category: str
    likelihood: int
    reason: str
    recommendation: str


class MechanicalSummary(BaseModel):
    confidence: float
    evidence_quality: str
    risk_level: Literal["low", "medium", "high"]
    risk_points: List[str]


class MechanicalDetail(BaseModel):
    metric: str
    label: str
    value: Optional[float]
    unit: str
    model: str
    r2: Optional[float]
    status: Literal["ok", "experimental", "unavailable"]


class MechanicalReport(BaseModel):
    material: str
    experimental: Literal[True]
    summary: MechanicalSummary
    details: List[MechanicalDetail]


class PredictResponse(BaseModel):
    job_id: str
    status: str
    risk_score: int
    failure_types: List[str]
    failure_categories: List[str] = Field(default_factory=list)
    failure_analysis: List[FailureAnalysisItem] = Field(default_factory=list)
    failure_reasons: List[str]
    recommendations: List[str]
    features: Dict[str, Any]
    model: str
    parameter_source: Literal[
        "gcode+defaults",
        "gcode+user_overrides",
        "user",
        "unknown",
    ] = "unknown"
    defaulted_parameters: List[str] = Field(default_factory=list)
    effective_print_params: Dict[str, Any] = Field(default_factory=dict)
    mechanical: Optional[MechanicalReport] = None


class JobResponse(BaseModel):
    job_id: str
    file_path: str
    file_name: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
