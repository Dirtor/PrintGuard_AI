from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from .print_params import PrintParams


class PredictRequest(BaseModel):
    file_path: str = Field(..., description="Relative or absolute path returned by /upload/")
    file_name: Optional[str] = None
    print_params: PrintParams = Field(..., description="User-selected slicer and print settings")


class FailureAnalysisItem(BaseModel):
    type: str
    type_id: str
    category: str
    likelihood: int
    reason: str
    recommendation: str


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


class JobResponse(BaseModel):
    job_id: str
    file_path: str
    file_name: str
    status: str
    created_at: str
    completed_at: Optional[str] = None
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
