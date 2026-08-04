from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class PrintParams(BaseModel):
    layer_height: float = Field(..., gt=0, le=1.0, description="Layer height in mm")
    wall_thickness: float = Field(..., gt=0, le=10, description="Wall thickness in mm")
    infill_density: int = Field(..., ge=0, le=100, description="Infill density percentage")
    infill_pattern: Literal["grid", "honeycomb"] = Field(..., description="Infill pattern")
    nozzle_temperature: int = Field(..., ge=150, le=300, description="Nozzle temperature in °C")
    bed_temperature: int = Field(..., ge=0, le=150, description="Bed temperature in °C")
    print_speed: int = Field(..., ge=1, le=200, description="Print speed in mm/s")
    material: Literal["pla", "abs", "petg"] = Field(..., description="Filament material")
    fan_speed: int = Field(..., ge=0, le=100, description="Part cooling fan speed percentage")

    def to_feature_dict(self) -> dict:
        return {
            "layer_height": self.layer_height,
            "wall_thickness": self.wall_thickness,
            "infill_density": self.infill_density,
            "infill_pattern": self.infill_pattern,
            "nozzle_temperature": self.nozzle_temperature,
            "bed_temperature": self.bed_temperature,
            "print_speed": self.print_speed,
            "material": self.material,
            "fan_speed": self.fan_speed,
        }


class PrintParamOverrides(BaseModel):
    layer_height: Optional[float] = Field(None, gt=0, le=1.0)
    wall_thickness: Optional[float] = Field(None, gt=0, le=10)
    infill_density: Optional[int] = Field(None, ge=0, le=100)
    infill_pattern: Optional[Literal["grid", "honeycomb"]] = None
    nozzle_temperature: Optional[int] = Field(None, ge=150, le=300)
    bed_temperature: Optional[int] = Field(None, ge=0, le=150)
    print_speed: Optional[int] = Field(None, ge=1, le=200)
    material: Optional[str] = Field(None, min_length=1, max_length=32)
    fan_speed: Optional[int] = Field(None, ge=0, le=100)

    def to_feature_dict(self) -> dict:
        return self.dict(exclude_none=True)
