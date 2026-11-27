"""
SmartAgri AI — FastAPI Backend Application.
Modular REST API combining supervised ML crop recommendation (with SHAP & OOD guardrails),
FAO-56 Penman-Monteith evapotranspiration, Mamdani Fuzzy Inference, NASA POWER weather
integration, SQLite assessment logging, and PDF advisory report generation.
"""
from __future__ import annotations
from datetime import datetime, timezone
import json
from typing import Any, Dict, List
from fastapi import Depends, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app.config import CORS_ORIGINS, IRRIGATION_ARTIFACTS_DIR, ML_ARTIFACTS_DIR
from app.database import Base, engine, get_db
from app.models import AssessmentRecord
from app.schemas import (
    AssessmentRequest,
    CropAssessmentOnlyRequest,
    IrrigationAssessmentOnlyRequest,
)
from app.services.crop_service import crop_service
from app.services.fao56_service import (
    FAO56_CROP_COEFFICIENTS,
    IRRIGATION_METHOD_EFFICIENCY,
    SOIL_TAW_MM_PER_M,
    evaluate_fao56_water_requirement,
)
from app.services.fuzzy_service import MamdaniIrrigationFIS
from app.services.report_service import generate_pdf_report
from app.services.weather_service import fetch_nasa_power_recent

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="SmartAgri AI API",
    description="Explainable Machine Learning and FAO-56 Grounded Fuzzy Logic Decision-Support API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS + ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Expose generated experiment figures statically for local dev (on Vercel CDN serves frontend/public/artifacts/)
if ML_ARTIFACTS_DIR.exists():
    app.mount("/artifacts/ml", StaticFiles(directory=str(ML_ARTIFACTS_DIR)), name="ml-artifacts")
if IRRIGATION_ARTIFACTS_DIR.exists():
    app.mount("/artifacts/irrigation", StaticFiles(directory=str(IRRIGATION_ARTIFACTS_DIR)), name="irrigation-artifacts")

fis_engine = MamdaniIrrigationFIS()


@app.get("/api/health")
def health_check() -> Dict[str, Any]:
    return {
        "status": "ok",
        "service": "SmartAgri AI",
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@app.get("/api/metadata")
def get_metadata() -> Dict[str, Any]:
    return {
        "supported_crops": sorted(FAO56_CROP_COEFFICIENTS.keys()),
        "growth_stages": ["initial", "development", "mid_season", "late_season"],
        "irrigation_methods": IRRIGATION_METHOD_EFFICIENCY,
        "soil_types": SOIL_TAW_MM_PER_M,
        "land_area_units": ["hectare", "acre", "bigha", "sqm"],
    }


@app.get("/api/weather/nasa-power")
def get_nasa_weather(latitude: float = 28.4744, longitude: float = 77.5040) -> Dict[str, Any]:
    return fetch_nasa_power_recent(latitude=latitude, longitude=longitude)


@app.post("/api/crop/recommend")
def recommend_crop_only(req: CropAssessmentOnlyRequest) -> Dict[str, Any]:
    return crop_service.predict(
        nitrogen=req.nitrogen,
        phosphorus=req.phosphorus,
        potassium=req.potassium,
        temperature_c=req.temperature_c,
        humidity_pct=req.humidity_pct,
        ph=req.ph,
        rainfall_mm=req.rainfall_mm,
    )


@app.post("/api/irrigation/assess")
def assess_irrigation_only(req: IrrigationAssessmentOnlyRequest) -> Dict[str, Any]:
    if req.temperature_c is None or req.humidity_pct is None:
        return {
            "status": "insufficient_data",
            "message": "Temperature and relative humidity are required to compute FAO-56 ET0.",
            "fao56": None,
            "fuzzy": fis_engine.evaluate(req.soil_moisture_pct, None, None),
        }

    doy = datetime.now(timezone.utc).timetuple().tm_yday
    fao = evaluate_fao56_water_requirement(
        t_mean_c=req.temperature_c,
        t_max_c=req.t_max_c,
        t_min_c=req.t_min_c,
        rh_mean_pct=req.humidity_pct,
        rainfall_mm_day=req.daily_rainfall_mm or 0.0,
        crop_name=req.crop_name,
        growth_stage=req.growth_stage,
        wind_speed_2m_ms=req.wind_speed_ms,
        solar_rad_mj_m2_day=req.solar_rad_mj_m2_day,
        latitude_deg=req.latitude_deg,
        day_of_year=doy,
        irrigation_method=req.irrigation_method,
        soil_type=req.soil_type,
        available_water_capacity_mm_m=req.available_water_capacity_mm_m,
    )
    fuzzy = fis_engine.evaluate(
        soil_moisture_pct=req.soil_moisture_pct,
        effective_rainfall_mm=fao.effective_rainfall_mm_day,
        etc_demand_mm_day=fao.etc_mm_day,
    )
    return {
        "status": "ok" if fuzzy["status"] == "ok" else fuzzy["status"],
        "fao56": fao.__dict__,
        "fuzzy": fuzzy,
    }


@app.post("/api/assess")
def full_assessment(req: AssessmentRequest, db: Session = Depends(get_db)) -> Dict[str, Any]:
    """
    Unified modular decision-support endpoint.
    Resolves optional weather via NASA POWER when coordinates are supplied,
    runs Crop Recommendation (if NPK+pH+climate present) and Irrigation Assessment
    independently, records explicit data provenance, and persists an audit log.
    """
    reliability_warnings: List[str] = []
    nasa_weather: Dict[str, Any] = {}
    if (
        req.weather.use_nasa_power_fallback
        and req.location.latitude is not None
        and req.location.longitude is not None
    ):
        nasa_weather = fetch_nasa_power_recent(req.location.latitude, req.location.longitude)

    # Resolve weather fields with explicit provenance tracking
    t_mean = req.weather.temperature_c if req.weather.temperature_c is not None else nasa_weather.get("temperature_c")
    rh = req.weather.humidity_pct if req.weather.humidity_pct is not None else nasa_weather.get("humidity_pct")
    t_max = req.weather.t_max_c if req.weather.t_max_c is not None else nasa_weather.get("t_max_c")
    t_min = req.weather.t_min_c if req.weather.t_min_c is not None else nasa_weather.get("t_min_c")
    wind = req.weather.wind_speed_ms if req.weather.wind_speed_ms is not None else nasa_weather.get("wind_speed_ms")
    solar = req.weather.solar_rad_mj_m2_day if req.weather.solar_rad_mj_m2_day is not None else nasa_weather.get("solar_rad_mj_m2_day")

    seasonal_rain = req.weather.rainfall_mm
    daily_rain = req.weather.daily_rainfall_mm
    if daily_rain is None and nasa_weather.get("daily_rainfall_mm") is not None:
        daily_rain = nasa_weather["daily_rainfall_mm"]
        reliability_warnings.append("Daily rainfall populated from NASA POWER gridded observation.")
    if daily_rain is None and req.weather.forecast_rainfall_3d_mm is not None:
        daily_rain = round(req.weather.forecast_rainfall_3d_mm / 3.0, 2)
    if daily_rain is None:
        daily_rain = 0.0
        reliability_warnings.append("24h rainfall not provided; assumed 0.0 mm/day for daily balance.")

    weather_source = "User Input"
    if req.weather.temperature_c is None and nasa_weather.get("temperature_c") is not None:
        weather_source = nasa_weather.get("source", "NASA POWER API")
        reliability_warnings.append(f"Air temperature & humidity sourced from {weather_source}.")

    # 1. Crop Recommendation Module (strictly requires N, P, K, pH, T, RH, seasonal rainfall)
    missing_crop = []
    if req.soil.nitrogen is None:
        missing_crop.append("nitrogen")
    if req.soil.phosphorus is None:
        missing_crop.append("phosphorus")
    if req.soil.potassium is None:
        missing_crop.append("potassium")
    if req.soil.ph is None:
        missing_crop.append("ph")
    if t_mean is None:
        missing_crop.append("temperature_c")
    if rh is None:
        missing_crop.append("humidity_pct")
    if seasonal_rain is None:
        missing_crop.append("rainfall_mm (seasonal)")

    if missing_crop:
        crop_result: Dict[str, Any] = {
            "status": "insufficient_data",
            "missing_inputs": missing_crop,
            "message": f"Crop recommendation requires: {', '.join(missing_crop)}.",
            "cautions": ["Missing soil NPK, pH, or seasonal rainfall prevents reliable crop classification."],
        }
        reliability_warnings.append(f"Crop classifier skipped due to missing: {', '.join(missing_crop)}.")
    else:
        crop_result = crop_service.predict(
            nitrogen=req.soil.nitrogen,
            phosphorus=req.soil.phosphorus,
            potassium=req.soil.potassium,
            temperature_c=t_mean,
            humidity_pct=rh,
            ph=req.soil.ph,
            rainfall_mm=seasonal_rain,
        )

    # 2. Irrigation Assessment Module (FAO-56 + Mamdani FIS)
    crop_for_kc = req.agriculture.current_crop
    if not crop_for_kc and crop_result.get("status") == "ok":
        crop_for_kc = crop_result["recommended_crop"]
        reliability_warnings.append(
            f"No current crop specified; FAO-56 Kc provisionally evaluated for candidate crop '{crop_for_kc}'."
        )

    if t_mean is None or rh is None:
        irrigation_result: Dict[str, Any] = {
            "status": "insufficient_data",
            "fao56": {"notes": ["Temperature and humidity are required to compute FAO-56 ET0."]},
            "fuzzy": fis_engine.evaluate(req.soil.soil_moisture_pct, None, None),
        }
        reliability_warnings.append("Irrigation FAO-56 & fuzzy module skipped because temperature or humidity is unavailable.")
    else:
        lat = req.location.latitude if req.location.latitude is not None else 28.4744
        doy = datetime.now(timezone.utc).timetuple().tm_yday
        fao = evaluate_fao56_water_requirement(
            t_mean_c=t_mean,
            t_max_c=t_max,
            t_min_c=t_min,
            rh_mean_pct=rh,
            rainfall_mm_day=daily_rain,
            crop_name=crop_for_kc,
            growth_stage=req.agriculture.growth_stage,
            wind_speed_2m_ms=wind,
            solar_rad_mj_m2_day=solar,
            latitude_deg=lat,
            day_of_year=doy,
            irrigation_method=req.agriculture.irrigation_method,
            soil_type=req.soil.soil_type,
            available_water_capacity_mm_m=req.soil.available_water_capacity_mm_m,
        )
        fuzzy = fis_engine.evaluate(
            soil_moisture_pct=req.soil.soil_moisture_pct,
            effective_rainfall_mm=fao.effective_rainfall_mm_day,
            etc_demand_mm_day=fao.etc_mm_day,
        )
        if fuzzy["status"] != "ok":
            reliability_warnings.append(
                "Soil moisture (%) was not provided; FAO-56 ETc is shown, but Mamdani fuzzy urgency requires soil moisture."
            )
        irrigation_result = {
            "status": "ok" if fuzzy["status"] == "ok" else "partial_fao56_only",
            "crop_used_for_kc": crop_for_kc or "generic_reference",
            "fao56": fao.__dict__,
            "fuzzy": fuzzy,
            "weather_history_7d": nasa_weather.get("history_7d", []),
        }

    response_payload: Dict[str, Any] = {
        "generated_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC"),
        "inputs": req.model_dump(),
        "resolved_weather": {
            "temperature_c": t_mean,
            "t_max_c": t_max,
            "t_min_c": t_min,
            "humidity_pct": rh,
            "wind_speed_ms": wind,
            "solar_rad_mj_m2_day": solar,
            "daily_rainfall_mm": daily_rain,
            "seasonal_rainfall_mm": seasonal_rain,
            "weather_source": weather_source,
        },
        "crop_recommendation": crop_result,
        "irrigation_assessment": irrigation_result,
        "reliability_warnings": reliability_warnings,
    }

    record = AssessmentRecord(
        country=req.location.country,
        state=req.location.state,
        district=req.location.district,
        village_or_city=req.location.village_or_city,
        latitude=req.location.latitude,
        longitude=req.location.longitude,
        selected_crop=req.agriculture.current_crop,
        recommended_crop=crop_result.get("recommended_crop"),
        irrigation_urgency=irrigation_result.get("fuzzy", {}).get("urgency_score"),
        net_irrigation_mm_day=irrigation_result.get("fao56", {}).get("net_irrigation_req_mm_day"),
        request_payload=req.model_dump(),
        response_payload=response_payload,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    response_payload["assessment_id"] = record.id
    return response_payload


@app.post("/api/report/pdf")
def export_report_pdf(assessment_payload: Dict[str, Any]) -> Response:
    pdf_bytes = generate_pdf_report(assessment_payload)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": "attachment; filename=SmartAgri_AI_Report.pdf"},
    )


@app.get("/api/assessments/recent")
def list_recent_assessments(limit: int = 10, db: Session = Depends(get_db)) -> List[Dict[str, Any]]:
    rows = db.query(AssessmentRecord).order_by(AssessmentRecord.id.desc()).limit(min(limit, 50)).all()
    return [
        {
            "id": r.id,
            "created_at": r.created_at.isoformat(),
            "location": f"{r.district or ''}, {r.state or ''}, {r.country or ''}".strip(", "),
            "recommended_crop": r.recommended_crop,
            "selected_crop": r.selected_crop,
            "irrigation_urgency": r.irrigation_urgency,
            "net_irrigation_mm_day": r.net_irrigation_mm_day,
        }
        for r in rows
    ]


@app.get("/api/research/summary")
def get_research_summary() -> Dict[str, Any]:
    ml_path = ML_ARTIFACTS_DIR / "ml_experiment_results.json"
    irr_path = IRRIGATION_ARTIFACTS_DIR / "irrigation_experiment_results.json"
    if not ml_path.exists() or not irr_path.exists():
        raise HTTPException(
            status_code=503,
            detail="Experiment artifacts not generated yet. Run ML and irrigation evaluation scripts first.",
        )
    return {
        "ml_experiments": json.loads(ml_path.read_text(encoding="utf-8")),
        "irrigation_experiments": json.loads(irr_path.read_text(encoding="utf-8")),
        "figures": {
            "eda_distributions": "/artifacts/ml/eda_feature_distributions.png",
            "eda_correlation": "/artifacts/ml/eda_correlation_heatmap.png",
            "ml_model_comparison": "/artifacts/ml/ml_model_comparison.png",
            "ml_confusion_matrix": "/artifacts/ml/ml_confusion_matrix_best.png",
            "ml_shap_importance": "/artifacts/ml/ml_feature_importance_shap.png",
            "fuzzy_membership_functions": "/artifacts/irrigation/fuzzy_membership_functions.png",
            "fuzzy_monotonicity": "/artifacts/irrigation/fuzzy_monotonicity_response.png",
            "irrigation_nasa_simulation": "/artifacts/irrigation/irrigation_fao56_nasa_simulation.png",
        },
    }
