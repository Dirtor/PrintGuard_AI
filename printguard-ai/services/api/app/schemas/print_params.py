from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class PrintParams(BaseModel):
    layer_height: float = Field(..., gt=0, le=1.0, description="Layer height in mm")
    wall_thickness: int = Field(..., ge=1, le=10, description="Wall thickness in mm")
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
