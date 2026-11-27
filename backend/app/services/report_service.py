"""
PDF Agricultural Advisory Report Generator using ReportLab.
"""
from __future__ import annotations
from datetime import datetime, timezone
from io import BytesIO
from typing import Any, Dict
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(assessment: Dict[str, Any]) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        rightMargin=1.8 * cm,
        leftMargin=1.8 * cm,
        topMargin=1.8 * cm,
        bottomMargin=1.8 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "TitleGreen", parent=styles["Title"], textColor=colors.HexColor("#1b4332"), fontSize=17, spaceAfter=6
    )
    h2_style = ParagraphStyle(
        "H2Green", parent=styles["Heading2"], textColor=colors.HexColor("#2d6a4f"), fontSize=12.5, spaceBefore=10, spaceAfter=4
    )
    body_style = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9.5, leading=13)
    note_style = ParagraphStyle(
        "Note", parent=styles["BodyText"], fontSize=8.5, textColor=colors.HexColor("#495057"), leading=11.5
    )

    story = []
    story.append(Paragraph("SmartAgri AI — Personalized Agricultural Decision Report", title_style))
    ts = assessment.get("generated_at") or datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    loc = assessment.get("inputs", {}).get("location", {})
    loc_str = ", ".join(
        [x for x in [loc.get("village_or_city"), loc.get("district"), loc.get("state"), loc.get("country")] if x]
    ) or "Not specified"
    if loc.get("latitude") is not None and loc.get("longitude") is not None:
        loc_str += f" ({loc['latitude']:.4f}, {loc['longitude']:.4f})"
    story.append(Paragraph(f"<b>Assessment Timestamp:</b> {ts} &nbsp;&nbsp;|&nbsp;&nbsp; <b>Location:</b> {loc_str}", note_style))
    story.append(Spacer(1, 8))

    # 1. Input Summary Table
    story.append(Paragraph("1. Soil, Weather & Agricultural Inputs", h2_style))
    soil = assessment.get("inputs", {}).get("soil", {})
    weather = assessment.get("resolved_weather", {})
    agri = assessment.get("inputs", {}).get("agriculture", {})
    input_rows = [
        ["Parameter", "Value", "Provenance"],
        ["Nitrogen (N) / Phosphorus (P) / Potassium (K)", f"{soil.get('nitrogen', 'N/A')} / {soil.get('phosphorus', 'N/A')} / {soil.get('potassium', 'N/A')}", "User Input"],
        ["Soil pH / Soil Type", f"{soil.get('ph', 'N/A')} / {soil.get('soil_type') or 'Not specified'}", "User Input"],
        ["Soil Moisture (%)", f"{soil.get('soil_moisture_pct', 'Not provided')}", "User / Sensor Input"],
        ["Temperature / Humidity", f"{weather.get('temperature_c', 'N/A')} °C / {weather.get('humidity_pct', 'N/A')} %", weather.get("weather_source", "User Input")],
        ["Rainfall (Seasonal / Daily)", f"{weather.get('seasonal_rainfall_mm', 'N/A')} mm / {weather.get('daily_rainfall_mm', 'N/A')} mm/day", weather.get("weather_source", "User Input")],
        ["Crop / Growth Stage / Method", f"{agri.get('current_crop') or 'Candidate'} / {agri.get('growth_stage')} / {agri.get('irrigation_method') or 'Unspecified'}", "User Input"],
        ["Land Area", f"{agri.get('land_area', 1.0)} {agri.get('land_area_unit', 'hectare')}", "User Input"],
    ]
    t1 = Table(input_rows, colWidths=[6.2 * cm, 6.2 * cm, 4.8 * cm])
    t1.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2d6a4f")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ced4da")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t1)

    # 2. Crop Recommendation
    story.append(Paragraph("2. Candidate Crop Recommendation (Supervised ML + SHAP)", h2_style))
    crop = assessment.get("crop_recommendation", {})
    if crop.get("status") == "ok":
        story.append(Paragraph(
            f"<b>Primary Candidate Crop:</b> {crop['recommended_crop'].title()} "
            f"(Model Probability: {crop['model_probability']*100:.1f}%, Model: {crop.get('model_used')})",
            body_style,
        ))
        alts = ", ".join([f"{a['crop'].title()} ({a['model_probability']*100:.1f}%)" for a in crop.get("alternatives", [])])
        story.append(Paragraph(f"<b>Alternative Candidates:</b> {alts or 'None'}", body_style))
        drivers = ", ".join([
            f"{d['feature']}={d['input_value']} (SHAP {d['shap_contribution']:+.3f})"
            for d in crop.get("feature_drivers_shap", [])[:4]
        ])
        story.append(Paragraph(f"<b>Top Feature Drivers:</b> {drivers}", body_style))
        if crop.get("ood_check", {}).get("is_out_of_distribution"):
            story.append(Paragraph(
                f"<b>Out-of-Distribution Warning:</b> {'; '.join(crop['ood_check'].get('warnings', []))}",
                note_style,
            ))
    else:
        story.append(Paragraph(f"Crop recommendation unavailable: {crop.get('message', 'Missing required NPK/pH/climate inputs.')}", note_style))

    # 3. Irrigation Assessment
    story.append(Paragraph("3. Smart Irrigation & FAO-56 Water Balance Assessment", h2_style))
    irr = assessment.get("irrigation_assessment", {})
    fao = irr.get("fao56", {})
    fuzzy = irr.get("fuzzy", {})
    irr_rows = [
        ["Metric", "Result", "Method / Provenance"],
        ["Reference Evapotranspiration (ET0)", f"{fao.get('et0_mm_day', 'N/A')} mm/day", "FAO-56 Penman-Monteith"],
        ["Crop Coefficient (Kc) & Crop ETc", f"Kc={fao.get('kc', 'N/A')} | ETc={fao.get('etc_mm_day', 'N/A')} mm/day", "FAO-56 Table 12"],
        ["Effective Rainfall (Peff)", f"{fao.get('effective_rainfall_mm_day', 'N/A')} mm/day", "USDA-SCS Effective Rain"],
        ["Net Crop Water Requirement", f"{fao.get('net_irrigation_req_mm_day', 'N/A')} mm/day", "FAO-56 Balance (ETc - Peff)"],
        ["Gross Irrigation Application", f"{fao.get('gross_irrigation_mm_day') or 'Omitted (method missing)'} mm/day", "Efficiency-Adjusted (if provided)"],
        ["Mamdani Fuzzy Urgency Score", f"{fuzzy.get('urgency_score', 'N/A')} / 100 ({fuzzy.get('urgency_category', 'N/A')})", "Mamdani FIS (27 rules)"],
    ]
    t2 = Table(irr_rows, colWidths=[6.2 * cm, 6.2 * cm, 4.8 * cm])
    t2.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1b4332")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#ced4da")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8f9fa")]),
        ("PADDING", (0, 0), (-1, -1), 5),
    ]))
    story.append(t2)
    story.append(Spacer(1, 5))
    story.append(Paragraph(f"<b>Recommended Timing:</b> {fuzzy.get('recommended_timing', 'N/A')}", body_style))

    top_rules = fuzzy.get("activated_rules", [])[:3]
    if top_rules:
        story.append(Paragraph("<b>Top Activated Fuzzy Rules:</b>", body_style))
        for r in top_rules:
            story.append(Paragraph(
                f"• [{r['rule_id']} | strength={r['firing_strength']:.2f}] IF {r['if_clause']} THEN {r['then_clause']}",
                note_style,
            ))

    # 4. Limitations & Disclaimers
    story.append(Paragraph("4. Limitations, Provenance & Agronomic Cautions", h2_style))
    all_notes = list(assessment.get("reliability_warnings", [])) + list(crop.get("cautions", [])) + list(fao.get("notes", []))
    for n in dict.fromkeys(all_notes):
        story.append(Paragraph(f"• {n}", note_style))
    story.append(Paragraph(
        "• Advisory Prototype Notice: SmartAgri AI distinguishes model probabilities, FAO-56 physics calculations, "
        "and Mamdani fuzzy urgency. It does not automate pumps or replace local agronomic extension services.",
        note_style,
    ))

    doc.build(story)
    return buf.getvalue()
