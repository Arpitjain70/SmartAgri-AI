"""Pydantic schemas for SmartAgri AI REST API."""
from __future__ import annotations
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field, field_validator


class LocationInput(BaseModel):
    country: str = Field(default="India", max_length=80)
    state: Optional[str] = Field(default=None, max_length=80)
    district: Optional[str] = Field(default=None, max_length=80)
    village_or_city: Optional[str] = Field(default=None, max_length=120)
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)


class SoilInput(BaseModel):
    nitrogen: Optional[float] = Field(default=None, ge=0.0, le=300.0, description="Soil N ratio/index (0-300)")
    phosphorus: Optional[float] = Field(default=None, ge=0.0, le=300.0, description="Soil P ratio/index (0-300)")
    potassium: Optional[float] = Field(default=None, ge=0.0, le=300.0, description="Soil K ratio/index (0-300)")
    ph: Optional[float] = Field(default=None, ge=2.5, le=10.5, description="Soil pH (2.5-10.5)")
    soil_type: Optional[str] = Field(default=None, max_length=50)
    soil_moisture_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0, description="Relative soil moisture (%)")
    available_water_capacity_mm_m: Optional[float] = Field(default=None, ge=20.0, le=350.0)


class WeatherInput(BaseModel):
    temperature_c: Optional[float] = Field(default=None, ge=-10.0, le=55.0)
    t_max_c: Optional[float] = Field(default=None, ge=-10.0, le=58.0)
    t_min_c: Optional[float] = Field(default=None, ge=-15.0, le=50.0)
    humidity_pct: Optional[float] = Field(default=None, ge=5.0, le=100.0)
    rainfall_mm: Optional[float] = Field(default=None, ge=0.0, le=5000.0, description="Seasonal/recent rainfall (mm)")
    daily_rainfall_mm: Optional[float] = Field(default=None, ge=0.0, le=500.0, description="24h rainfall (mm/day)")
    wind_speed_ms: Optional[float] = Field(default=None, ge=0.0, le=30.0)
    solar_rad_mj_m2_day: Optional[float] = Field(default=None, ge=0.0, le=40.0)
    forecast_rainfall_3d_mm: Optional[float] = Field(default=None, ge=0.0, le=500.0)
    use_nasa_power_fallback: bool = Field(default=True, description="Fetch NASA POWER weather when coordinates are available")


class AgriculturalInput(BaseModel):
    land_area: Optional[float] = Field(default=1.0, gt=0.0, le=100000.0)
    land_area_unit: str = Field(default="hectare", max_length=20)
    current_crop: Optional[str] = Field(default=None, max_length=64)
    intended_planting_date: Optional[str] = Field(default=None, max_length=32)
    growth_stage: str = Field(default="mid_season", max_length=32)
    irrigation_method: Optional[str] = Field(default=None, max_length=32)
    water_availability: Optional[str] = Field(default="moderate", max_length=32)

    @field_validator("land_area_unit")
    @classmethod
    def check_unit(cls, v: str) -> str:
        allowed = {"hectare", "acre", "bigha", "sqm"}
        val = v.strip().lower()
        return val if val in allowed else "hectare"


class AssessmentRequest(BaseModel):
    location: LocationInput = Field(default_factory=LocationInput)
    soil: SoilInput = Field(default_factory=SoilInput)
    weather: WeatherInput = Field(default_factory=WeatherInput)
    agriculture: AgriculturalInput = Field(default_factory=AgriculturalInput)


class CropAssessmentOnlyRequest(BaseModel):
    nitrogen: float = Field(..., ge=0.0, le=300.0)
    phosphorus: float = Field(..., ge=0.0, le=300.0)
    potassium: float = Field(..., ge=0.0, le=300.0)
    ph: float = Field(..., ge=2.5, le=10.5)
    temperature_c: float = Field(..., ge=-10.0, le=55.0)
    humidity_pct: float = Field(..., ge=5.0, le=100.0)
    rainfall_mm: float = Field(..., ge=0.0, le=5000.0)


class IrrigationAssessmentOnlyRequest(BaseModel):
    soil_moisture_pct: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    temperature_c: Optional[float] = Field(default=None, ge=-10.0, le=55.0)
    t_max_c: Optional[float] = Field(default=None, ge=-10.0, le=58.0)
    t_min_c: Optional[float] = Field(default=None, ge=-15.0, le=50.0)
    humidity_pct: Optional[float] = Field(default=None, ge=5.0, le=100.0)
    daily_rainfall_mm: Optional[float] = Field(default=0.0, ge=0.0, le=500.0)
    wind_speed_ms: Optional[float] = Field(default=None, ge=0.0, le=30.0)
    solar_rad_mj_m2_day: Optional[float] = Field(default=None, ge=0.0, le=40.0)
    crop_name: Optional[str] = Field(default=None, max_length=64)
    growth_stage: str = Field(default="mid_season")
    irrigation_method: Optional[str] = Field(default=None)
    soil_type: Optional[str] = Field(default=None)
    available_water_capacity_mm_m: Optional[float] = Field(default=None, ge=20.0, le=350.0)
    latitude_deg: float = Field(default=28.47, ge=-90.0, le=90.0)
    land_area_ha: float = Field(default=1.0, gt=0.0)
