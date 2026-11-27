"""
Automated Unit & Integration Tests for SmartAgri AI (ML, FAO-56, Fuzzy FIS, FastAPI routes, SQLite, PDF).
Calls FastAPI route handlers directly with Pydantic models and SQLite SessionLocal so tests run
deterministically without requiring socket binding.
"""
import sys
from pathlib import Path
from pydantic import ValidationError
import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.database import SessionLocal
from app.main import (
    assess_irrigation_only,
    export_report_pdf,
    full_assessment,
    get_metadata,
    get_research_summary,
    health_check,
    list_recent_assessments,
    recommend_crop_only,
)
from app.schemas import (
    AgriculturalInput,
    AssessmentRequest,
    CropAssessmentOnlyRequest,
    IrrigationAssessmentOnlyRequest,
    LocationInput,
    SoilInput,
    WeatherInput,
)
from app.services.fao56_service import evaluate_fao56_water_requirement
from app.services.fuzzy_service import MamdaniIrrigationFIS


def test_health_and_metadata():
    h = health_check()
    assert h["status"] == "ok"
    m = get_metadata()
    assert len(m["supported_crops"]) == 22
    assert "drip" in m["irrigation_methods"]


def test_fuzzy_monotonicity_and_missing_safety():
    fis = MamdaniIrrigationFIS()
    missing = fis.evaluate(None, 2.0, 5.0)
    assert missing["status"] == "insufficient_data"
    assert missing["urgency_score"] is None

    invalid = fis.evaluate(125.0, 2.0, 5.0)
    assert invalid["status"] == "invalid_input"

    dry = fis.evaluate(15.0, 0.0, 7.0)
    wet = fis.evaluate(85.0, 0.0, 7.0)
    assert dry["status"] == "ok" and wet["status"] == "ok"
    assert dry["urgency_score"] > wet["urgency_score"]
    assert dry["total_rules_fired"] >= 1


def test_fao56_gross_omission_when_method_missing():
    res = evaluate_fao56_water_requirement(
        t_mean_c=30.0,
        rh_mean_pct=50.0,
        rainfall_mm_day=0.0,
        crop_name="maize",
        growth_stage="mid_season",
        irrigation_method=None,
    )
    assert res.et0_mm_day > 0
    assert res.etc_mm_day == round(1.2 * res.et0_mm_day, 3)
    assert res.gross_irrigation_mm_day is None
    assert "irrigation_method" in res.missing_for_gross


def test_crop_ood_detection_and_validation():
    with pytest.raises(ValidationError):
        SoilInput(soil_moisture_pct=150.0)

    ood_req = CropAssessmentOnlyRequest(
        nitrogen=220, phosphorus=8, potassium=260, ph=9.2,
        temperature_c=46.0, humidity_pct=12.0, rainfall_mm=10.0,
    )
    out = recommend_crop_only(ood_req)
    assert out["status"] == "ok"
    assert out["ood_check"]["is_out_of_distribution"] is True


def test_irrigation_only_missing_weather():
    req = IrrigationAssessmentOnlyRequest(soil_moisture_pct=30.0, temperature_c=None, humidity_pct=None)
    out = assess_irrigation_only(req)
    assert out["status"] == "insufficient_data"


def test_full_assessment_db_persistence_and_pdf_export():
    req = AssessmentRequest(
        location=LocationInput(
            country="India", state="Uttar Pradesh", district="Gautam Buddha Nagar",
            village_or_city="Greater Noida", latitude=28.4744, longitude=77.5040,
        ),
        soil=SoilInput(
            nitrogen=90, phosphorus=42, potassium=43, ph=6.5,
            soil_type="loam", soil_moisture_pct=28,
        ),
        weather=WeatherInput(
            temperature_c=24.5, humidity_pct=82.0, rainfall_mm=210.0,
            daily_rainfall_mm=1.0, use_nasa_power_fallback=False,
        ),
        agriculture=AgriculturalInput(
            land_area=2.0, land_area_unit="hectare",
            growth_stage="mid_season", irrigation_method="drip",
        ),
    )
    db = SessionLocal()
    try:
        data = full_assessment(req, db=db)
    finally:
        db.close()

    assert data["assessment_id"] >= 1
    assert data["crop_recommendation"]["status"] == "ok"
    assert data["crop_recommendation"]["recommended_crop"] in ("rice", "jute", "coffee", "maize", "papaya")
    assert len(data["crop_recommendation"]["feature_drivers_shap"]) == 7
    assert data["irrigation_assessment"]["fuzzy"]["status"] == "ok"
    assert data["irrigation_assessment"]["fao56"]["gross_irrigation_mm_day"] is not None

    pdf_resp = export_report_pdf(data)
    assert pdf_resp.media_type == "application/pdf"
    assert pdf_resp.body[:4] == b"%PDF"

    db2 = SessionLocal()
    try:
        recent = list_recent_assessments(limit=5, db=db2)
    finally:
        db2.close()
    assert len(recent) >= 1


def test_research_summary_endpoint():
    body = get_research_summary()
    assert "ml_experiments" in body
    assert "irrigation_experiments" in body
    assert len(body["figures"]) == 8


def test_vercel_services_config_and_portable_parity():
    import json
    import joblib
    import numpy as np
    import pandas as pd
    import shap

    vc = json.loads((ROOT / "vercel.json").read_text(encoding="utf-8"))
    assert "services" in vc
    assert set(vc["services"].keys()) == {"backend", "frontend"}
    assert vc["services"]["backend"]["root"] == "backend"
    assert vc["services"]["frontend"]["root"] == "frontend"

    rf = joblib.load(ROOT / "backend" / "ml" / "artifacts" / "best_crop_model.joblib")
    exp = shap.TreeExplainer(rf)
    from app.services.crop_service import crop_service

    crop_service.load()
    sample = {"N": 90.0, "P": 42.0, "K": 43.0, "temperature": 24.5, "humidity": 82.0, "ph": 6.5, "rainfall": 210.0}
    x_df = pd.DataFrame([sample])
    x_vec = np.array(list(sample.values()), dtype=np.float64)

    sk_probs = rf.predict_proba(x_df)[0]
    port_probs = crop_service.rf.predict_proba_single(x_vec)
    assert np.max(np.abs(sk_probs - port_probs)) < 1e-12

    sk_shap = np.asarray(exp.shap_values(x_df))[0]
    port_shap = crop_service.rf.shap_values_single(x_vec)
    assert np.max(np.abs(sk_shap - port_shap)) < 1e-12
