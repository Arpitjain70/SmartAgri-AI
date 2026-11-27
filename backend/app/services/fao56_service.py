"""
FAO-56 Reference Evapotranspiration (Penman-Monteith), Crop Coefficients (Kc),
Effective Rainfall, and Soil-Water Balance Module.

Reference:
Allen, R. G., Pereira, L. S., Raes, D., & Smith, M. (1998).
Crop evapotranspiration - Guidelines for computing crop water requirements.
FAO Irrigation and Drainage Paper No. 56, Rome, Italy.
"""
from __future__ import annotations
import math
from dataclasses import dataclass
from typing import Dict, Optional, Tuple


# FAO-56 Table 12 single crop coefficients (Kc_ini, Kc_mid, Kc_end) and nominal rooting depth (m)
# Mapped to all 22 crop classes in the Crop Recommendation Dataset.
# Note: Some perennial/tropical crops (e.g., coconut, papaya, pomegranate) use representative FAO-56
# orchard/tropical-crop coefficients documented in Table 12 and FAO guidelines.
FAO56_CROP_COEFFICIENTS: Dict[str, Dict[str, float]] = {
    "rice": {"kc_ini": 1.05, "kc_mid": 1.20, "kc_end": 0.90, "root_depth_m": 0.5, "depletion_p": 0.20},
    "maize": {"kc_ini": 0.30, "kc_mid": 1.20, "kc_end": 0.35, "root_depth_m": 1.0, "depletion_p": 0.55},
    "chickpea": {"kc_ini": 0.40, "kc_mid": 1.00, "kc_end": 0.35, "root_depth_m": 0.8, "depletion_p": 0.50},
    "kidneybeans": {"kc_ini": 0.40, "kc_mid": 1.15, "kc_end": 0.35, "root_depth_m": 0.7, "depletion_p": 0.45},
    "pigeonpeas": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.45, "root_depth_m": 1.0, "depletion_p": 0.50},
    "mothbeans": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.35, "root_depth_m": 0.7, "depletion_p": 0.45},
    "mungbean": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.35, "root_depth_m": 0.7, "depletion_p": 0.45},
    "blackgram": {"kc_ini": 0.40, "kc_mid": 1.05, "kc_end": 0.35, "root_depth_m": 0.7, "depletion_p": 0.45},
    "lentil": {"kc_ini": 0.40, "kc_mid": 1.10, "kc_end": 0.30, "root_depth_m": 0.7, "depletion_p": 0.50},
    "pomegranate": {"kc_ini": 0.55, "kc_mid": 0.90, "kc_end": 0.65, "root_depth_m": 1.2, "depletion_p": 0.50},
    "banana": {"kc_ini": 0.50, "kc_mid": 1.10, "kc_end": 1.00, "root_depth_m": 0.7, "depletion_p": 0.35},
    "mango": {"kc_ini": 0.75, "kc_mid": 0.90, "kc_end": 0.80, "root_depth_m": 1.5, "depletion_p": 0.50},
    "grapes": {"kc_ini": 0.30, "kc_mid": 0.85, "kc_end": 0.45, "root_depth_m": 1.2, "depletion_p": 0.45},
    "watermelon": {"kc_ini": 0.40, "kc_mid": 1.00, "kc_end": 0.75, "root_depth_m": 0.8, "depletion_p": 0.40},
    "muskmelon": {"kc_ini": 0.50, "kc_mid": 1.05, "kc_end": 0.75, "root_depth_m": 0.8, "depletion_p": 0.40},
    "apple": {"kc_ini": 0.45, "kc_mid": 0.95, "kc_end": 0.70, "root_depth_m": 1.2, "depletion_p": 0.50},
    "orange": {"kc_ini": 0.65, "kc_mid": 0.70, "kc_end": 0.65, "root_depth_m": 1.2, "depletion_p": 0.50},
    "papaya": {"kc_ini": 0.85, "kc_mid": 1.05, "kc_end": 0.90, "root_depth_m": 1.0, "depletion_p": 0.40},
    "coconut": {"kc_ini": 0.95, "kc_mid": 1.00, "kc_end": 0.95, "root_depth_m": 1.5, "depletion_p": 0.45},
    "cotton": {"kc_ini": 0.35, "kc_mid": 1.15, "kc_end": 0.70, "root_depth_m": 1.2, "depletion_p": 0.65},
    "jute": {"kc_ini": 0.45, "kc_mid": 1.15, "kc_end": 0.60, "root_depth_m": 0.8, "depletion_p": 0.45},
    "coffee": {"kc_ini": 0.90, "kc_mid": 0.95, "kc_end": 0.95, "root_depth_m": 1.2, "depletion_p": 0.40},
}

IRRIGATION_METHOD_EFFICIENCY: Dict[str, float] = {
    "drip": 0.90,
    "sprinkler": 0.75,
    "furrow": 0.60,
    "flood": 0.50,
    "basin": 0.60,
}

# Typical Total Available Water (mm water per meter soil depth) by soil texture
SOIL_TAW_MM_PER_M: Dict[str, float] = {
    "sandy": 70.0,
    "sandy loam": 110.0,
    "loam": 150.0,
    "clay loam": 175.0,
    "silty clay": 185.0,
    "clay": 190.0,
    "black cotton": 195.0,
    "alluvial": 150.0,
    "red": 120.0,
}


@dataclass
class FAO56Result:
    et0_mm_day: float
    et0_method: str
    kc: float
    crop_stage: str
    etc_mm_day: float
    effective_rainfall_mm_day: float
    net_irrigation_req_mm_day: float
    gross_irrigation_mm_day: Optional[float]
    gross_irrigation_liters_per_ha: Optional[float]
    irrigation_efficiency: Optional[float]
    missing_for_gross: list[str]
    notes: list[str]


def compute_et0_penman_monteith(
    t_mean_c: float,
    t_max_c: Optional[float] = None,
    t_min_c: Optional[float] = None,
    rh_mean_pct: float = 60.0,
    wind_speed_2m_ms: Optional[float] = None,
    solar_rad_mj_m2_day: Optional[float] = None,
    latitude_deg: float = 28.47,
    elevation_m: float = 200.0,
    day_of_year: int = 180,
) -> Tuple[float, str]:
    """
    Compute daily FAO-56 Penman-Monteith reference evapotranspiration (ET0, mm/day).
    When solar radiation or T_max/T_min/wind are omitted, falls back cleanly using
    FAO-56 Chapter 3 missing-data estimation (e.g., default u2 = 2.0 m/s, Angstrom/Hargreaves Rs)
    and tags the exact calculation method used.
    """
    used_full_pm = (
        t_max_c is not None
        and t_min_c is not None
        and wind_speed_2m_ms is not None
        and solar_rad_mj_m2_day is not None
    )

    if t_max_c is None or t_min_c is None:
        # Assume diurnal range of 10 C if only Tmean provided
        t_max = t_mean_c + 5.0
        t_min = t_mean_c - 5.0
    else:
        t_max = max(t_max_c, t_min_c)
        t_min = min(t_max_c, t_min_c)
        t_mean_c = 0.5 * (t_max + t_min)

    u2 = max(0.5, wind_speed_2m_ms) if wind_speed_2m_ms is not None else 2.0  # FAO-56 default 2.0 m/s

    # Atmospheric pressure P (kPa) and psychrometric constant gamma (kPa/C)
    p_kpa = 101.3 * ((293.0 - 0.0065 * elevation_m) / 293.0) ** 5.26
    gamma = 0.000665 * p_kpa

    # Saturation vapor pressure es (kPa) and slope delta (kPa/C)
    def e0(t: float) -> float:
        return 0.6108 * math.exp((17.27 * t) / (t + 237.3))

    es = 0.5 * (e0(t_max) + e0(t_min))
    delta = (4098.0 * e0(t_mean_c)) / ((t_mean_c + 237.3) ** 2)

    # Actual vapor pressure ea from mean relative humidity (%)
    rh_clamped = max(5.0, min(100.0, rh_mean_pct))
    ea = es * (rh_clamped / 100.0)

    # Extraterrestrial radiation Ra (MJ/m2/day)
    lat_rad = math.radians(latitude_deg)
    dr = 1.0 + 0.033 * math.cos((2.0 * math.pi / 365.0) * day_of_year)
    decl = 0.409 * math.sin((2.0 * math.pi / 365.0) * day_of_year - 1.39)
    ws = math.acos(max(-1.0, min(1.0, -math.tan(lat_rad) * math.tan(decl))))
    gsc = 0.0820
    ra = (24.0 * 60.0 / math.pi) * gsc * dr * (
        ws * math.sin(lat_rad) * math.sin(decl)
        + math.cos(lat_rad) * math.cos(decl) * math.sin(ws)
    )

    if solar_rad_mj_m2_day is not None:
        rs = max(0.0, solar_rad_mj_m2_day)
    else:
        # Hargreaves radiation formula (FAO-56 Eq. 50, kRs = 0.16 interior)
        rs = 0.16 * math.sqrt(max(0.1, t_max - t_min)) * ra

    rso = (0.75 + 2e-5 * elevation_m) * ra
    rns = (1.0 - 0.23) * rs  # albedo = 0.23

    # Net longwave radiation Rnl
    sigma = 4.903e-9
    tmax_k4 = (t_max + 273.16) ** 4
    tmin_k4 = (t_min + 273.16) ** 4
    rs_rso = min(1.0, max(0.25, rs / max(rso, 0.1)))
    rnl = (
        sigma
        * 0.5 * (tmax_k4 + tmin_k4)
        * (0.34 - 0.14 * math.sqrt(max(0.0, ea)))
        * (1.35 * rs_rso - 0.35)
    )
    rn = rns - rnl
    g = 0.0  # Daily soil heat flux assumed negligible (FAO-56)

    num = 0.408 * delta * (rn - g) + gamma * (900.0 / (t_mean_c + 273.0)) * u2 * max(0.0, es - ea)
    den = delta + gamma * (1.0 + 0.34 * u2)
    et0 = max(0.0, num / den)

    method = "FAO-56 Penman-Monteith (full meteorological inputs)" if used_full_pm else "FAO-56 Penman-Monteith (with FAO-56 missing-data radiation/wind estimates)"
    return round(et0, 3), method


def get_crop_kc(crop_name: Optional[str], growth_stage: str = "mid_season") -> Tuple[float, str]:
    """Return FAO-56 Table 12 Kc for the given crop and growth stage."""
    stage_norm = (growth_stage or "mid_season").strip().lower()
    if crop_name and crop_name.strip().lower() in FAO56_CROP_COEFFICIENTS:
        coeffs = FAO56_CROP_COEFFICIENTS[crop_name.strip().lower()]
    else:
        # Generic field crop reference fallback
        coeffs = {"kc_ini": 0.45, "kc_mid": 1.10, "kc_end": 0.50}

    if stage_norm in ("initial", "init", "germination", "sowing"):
        return coeffs["kc_ini"], "initial"
    if stage_norm in ("development", "vegetative", "dev"):
        return round(0.5 * (coeffs["kc_ini"] + coeffs["kc_mid"]), 2), "development"
    if stage_norm in ("late", "late_season", "maturity", "harvest"):
        return coeffs["kc_end"], "late_season"
    return coeffs["kc_mid"], "mid_season"


def compute_effective_rainfall_daily(rainfall_mm_day: float) -> float:
    """
    USDA-SCS / FAO-CROPWAT daily effective rainfall approximation.
    Accounts for runoff and deep percolation losses on heavy rainfall events.
    """
    p = max(0.0, rainfall_mm_day)
    if p <= 2.0:
        return round(p * 0.5, 3)  # light drizzle largely intercepted/evaporated
    if p <= 25.0:
        return round(p * 0.8, 3)
    return round(20.0 + (p - 25.0) * 0.5, 3)


def evaluate_fao56_water_requirement(
    t_mean_c: float,
    rh_mean_pct: float,
    rainfall_mm_day: float,
    crop_name: Optional[str] = None,
    growth_stage: str = "mid_season",
    t_max_c: Optional[float] = None,
    t_min_c: Optional[float] = None,
    wind_speed_2m_ms: Optional[float] = None,
    solar_rad_mj_m2_day: Optional[float] = None,
    latitude_deg: float = 28.47,
    elevation_m: float = 200.0,
    day_of_year: int = 180,
    irrigation_method: Optional[str] = None,
    soil_type: Optional[str] = None,
    available_water_capacity_mm_m: Optional[float] = None,
) -> FAO56Result:
    """
    Calculate ET0, Kc, ETc, effective rainfall, net irrigation requirement, and
    (only if irrigation method is specified) efficiency-adjusted gross application.
    """
    notes: list[str] = []
    et0, et0_method = compute_et0_penman_monteith(
        t_mean_c=t_mean_c,
        t_max_c=t_max_c,
        t_min_c=t_min_c,
        rh_mean_pct=rh_mean_pct,
        wind_speed_2m_ms=wind_speed_2m_ms,
        solar_rad_mj_m2_day=solar_rad_mj_m2_day,
        latitude_deg=latitude_deg,
        elevation_m=elevation_m,
        day_of_year=day_of_year,
    )
    kc, stage_clean = get_crop_kc(crop_name, growth_stage)
    etc = round(kc * et0, 3)
    peff = compute_effective_rainfall_daily(rainfall_mm_day)
    net_req = round(max(0.0, etc - peff), 3)

    if crop_name is None or crop_name.strip().lower() not in FAO56_CROP_COEFFICIENTS:
        notes.append("Crop not specified or unmapped; generic reference Kc used.")

    missing_for_gross: list[str] = []
    eff = None
    if irrigation_method and irrigation_method.strip().lower() in IRRIGATION_METHOD_EFFICIENCY:
        eff = IRRIGATION_METHOD_EFFICIENCY[irrigation_method.strip().lower()]
    else:
        missing_for_gross.append("irrigation_method")

    if available_water_capacity_mm_m is None and (
        not soil_type or soil_type.strip().lower() not in SOIL_TAW_MM_PER_M
    ):
        missing_for_gross.append("soil_type_or_available_water_capacity")

    gross_mm: Optional[float] = None
    gross_l_ha: Optional[float] = None
    if eff is not None:
        gross_mm = round(net_req / eff, 3)
        # 1 mm over 1 hectare = 10,000 liters
        gross_l_ha = round(gross_mm * 10000.0, 1)
        if "soil_type_or_available_water_capacity" in missing_for_gross:
            notes.append(
                "Gross irrigation depth reflects method efficiency only; soil water-holding capacity "
                "(TAW/RAW) is missing so irrigation interval cannot be finalized."
            )
    else:
        notes.append(
            "Gross irrigation volume omitted because irrigation method efficiency is unavailable."
        )

    return FAO56Result(
        et0_mm_day=et0,
        et0_method=et0_method,
        kc=kc,
        crop_stage=stage_clean,
        etc_mm_day=etc,
        effective_rainfall_mm_day=peff,
        net_irrigation_req_mm_day=net_req,
        gross_irrigation_mm_day=gross_mm,
        gross_irrigation_liters_per_ha=gross_l_ha,
        irrigation_efficiency=eff,
        missing_for_gross=missing_for_gross,
        notes=notes,
    )
