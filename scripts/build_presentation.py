"""
Phase 12G: Build 14-Slide Academic PowerPoint Presentation using python-pptx.
Uses real verified experimental results and generated publication figures.
"""
from pathlib import Path
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
FIG_DIR = ROOT / "paper" / "figures"
OUT_PPTX = ROOT / "presentation" / "SmartAgri_AI_Presentation.pptx"
OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)

DARK_GREEN = RGBColor(27, 67, 50)
MID_GREEN = RGBColor(45, 106, 79)
DARK_TEXT = RGBColor(30, 41, 59)
MUTED_TEXT = RGBColor(100, 116, 139)
WHITE = RGBColor(255, 255, 255)


def add_header(slide, title_text: str, subtitle_text: str = ""):
    bar = slide.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(1.05))
    bar.fill.solid()
    bar.fill.fore_color.rgb = DARK_GREEN
    bar.line.fill.background()

    tb = slide.shapes.add_textbox(Inches(0.6), Inches(0.15), Inches(12.1), Inches(0.8))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = title_text
    p.font.size = Pt(24)
    p.font.bold = True
    p.font.color.rgb = WHITE
    if subtitle_text:
        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.size = Pt(12)
        p2.font.color.rgb = RGBColor(216, 243, 220)


def add_bullets(slide, x, y, w, h, bullets, font_size=15):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    for i, b in enumerate(bullets):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = f"• {b}"
        p.font.size = Pt(font_size)
        p.font.color.rgb = DARK_TEXT
        p.space_after = Pt(8)


def main():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]

    # Slide 1: Title Slide
    s1 = prs.slides.add_slide(blank)
    bg = s1.shapes.add_shape(1, Inches(0), Inches(0), Inches(13.333), Inches(7.5))
    bg.fill.solid()
    bg.fill.fore_color.rgb = DARK_GREEN
    bg.line.fill.background()
    tb = s1.shapes.add_textbox(Inches(1.0), Inches(1.7), Inches(11.3), Inches(4.5))
    tf = tb.text_frame
    tf.word_wrap = True
    p = tf.paragraphs[0]
    p.text = "An Explainable Machine Learning and FAO-56–Grounded Fuzzy Logic Framework for Crop Recommendation and Precision Irrigation Decision Support"
    p.font.size = Pt(30)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p2 = tf.add_paragraph()
    p2.text = "\nSmartAgri AI — Research & Full-Stack Platform"
    p2.font.size = Pt(20)
    p2.font.color.rgb = RGBColor(149, 213, 178)
    p3 = tf.add_paragraph()
    p3.text = "\nArpit Jain & Amit Kumar | Under the Guidance of Mr. Mohd. Faiz\nSchool of Computer Science and Engineering, Galgotias University, Greater Noida, India"
    p3.font.size = Pt(15)
    p3.font.color.rgb = RGBColor(216, 243, 220)

    # Slide 2: Motivation & Problem Statement
    s2 = prs.slides.add_slide(blank)
    add_header(s2, "1. Motivation & Problem Statement", "Separating pre-planting crop selection from in-season irrigation scheduling")
    add_bullets(s2, 0.7, 1.4, 11.8, 5.5, [
        "Agricultural planning spans distinct timescales: pre-planting crop selection vs. repeated daily irrigation scheduling.",
        "Existing ML crop recommenders frequently act as black boxes and conflate classification accuracy with yield/profit optimality.",
        "Many published fuzzy irrigation systems rely on ad-hoc thresholds disconnected from evapotranspiration physics (FAO-56).",
        "Goal: Build an implemented, reproducible, provenance-aware software prototype (SmartAgri AI) combining SHAP-explained ML with FAO-56 Penman-Monteith and a formal 27-rule Mamdani FIS.",
    ], 16)

    # Slide 3: Literature Review & Research Gaps
    s3 = prs.slides.add_slide(blank)
    add_header(s3, "2. Literature Synthesis & Identified Research Gaps", "Building responsibly on peer-reviewed IEEE, Elsevier, Springer & MDPI work")
    add_bullets(s3, 0.7, 1.4, 11.8, 5.5, [
        "ML Crop Studies (Dey et al., 2024; Afzal et al., 2025; Shams et al., 2024): High benchmark accuracy, but limited OOD guardrails and error analysis.",
        "Fuzzy Irrigation (Neugebauer et al., 2023; Bukhari et al., 2024): Sensitive to membership design; often lacks published rule-coverage and monotonicity proofs.",
        "Integrated Platforms (Patil et al., 2023; Saha et al., 2025): Integration alone is not novel; weak separation between urgency scores and physical water depth.",
        "Gaps Addressed: (1) Non-merged provenance-tagged data, (2) SHAP + Mahalanobis OOD detection, (3) FAO-56 ETc + Mamdani FIS, (4) Dual verification against NASA POWER & IoT logs.",
    ], 15)

    # Slide 4: Research Questions & Core Contributions
    s4 = prs.slides.add_slide(blank)
    add_header(s4, "3. Research Questions & Key Contributions", "Measurable engineering and scientific outcomes")
    add_bullets(s4, 0.7, 1.4, 11.8, 5.5, [
        "RQ1: How accurately do 6 supervised classifiers predict 22 crops under leakage-controlled 5-fold CV and held-out testing?",
        "RQ2: How do SHAP attributions and Mahalanobis OOD bounds explain predictions and flag unreliable extrapolation?",
        "RQ3: How can FAO-56 Penman-Monteith ET0 and Table-12 Kc ground a 27-rule Mamdani FIS?",
        "RQ4: Does the FIS satisfy formal consistency checks and align with NASA POWER water balance & Mendeley IoT logs?",
        "Contribution: Full-stack FastAPI + React/TS platform, PDF reporting, reproducible scripts, and rigorous empirical evaluation.",
    ], 15)

    # Slide 5: Verified Datasets & Compatibility
    s5 = prs.slides.add_slide(blank)
    add_header(s5, "4. Verified Real Datasets & Provenance Strategy", "Zero fabricated data — strict separation across incompatible schemas")
    add_bullets(s5, 0.7, 1.4, 11.8, 5.5, [
        "Kaggle Crop Recommendation (Apache 2.0): 2,200 rows, 7 features (N, P, K, T, RH, pH, rainfall), 22 balanced crops, 0 missing/duplicates.",
        "NASA POWER Agroclimatology API (Public Domain): Real 2024 daily weather (366 days each) for Greater Noida (28.47°N, 77.50°E) and Pune.",
        "FAO-56 Paper No. 56 Table 12 (Allen et al., 1998): Stage-wise Kc coefficients mapped to all 22 crops.",
        "Mendeley IoT Sensor Dataset (DOI: 10.17632/fpdwmm7nrb.1, CC BY NC 3.0): 3,000 real soil-moisture, temp, humidity & motor on/off logs.",
        "Compatibility Rule: Crop and IoT datasets are NEVER falsely merged; each module consumes only its validated schema.",
    ], 15)

    # Slide 6: Exploratory Data Analysis
    s6 = prs.slides.add_slide(blank)
    add_header(s6, "5. Crop Dataset Exploratory Data Analysis", "Feature correlations and distributions (N=2,200)")
    s6.shapes.add_picture(str(FIG_DIR / "eda_correlation_heatmap.png"), Inches(0.6), Inches(1.3), width=Inches(5.6))
    s6.shapes.add_picture(str(FIG_DIR / "eda_feature_distributions.png"), Inches(6.4), Inches(1.7), width=Inches(6.5))

    # Slide 7: System Architecture
    s7 = prs.slides.add_slide(blank)
    add_header(s7, "6. Modular System Architecture", "FastAPI + Scikit-learn/XGBoost/SHAP + FAO-56 + Mamdani FIS + React/TS")
    s7.shapes.add_picture(str(FIG_DIR / "system_architecture.png"), Inches(1.0), Inches(1.3), width=Inches(11.3))

    # Slide 8: ML Crop Recommendation Methodology & Results
    s8 = prs.slides.add_slide(blank)
    add_header(s8, "7. Crop Classification Benchmark Results", "Stratified 80/20 split (N_train=1,760, N_test=440) + 5-fold CV")
    s8.shapes.add_picture(str(FIG_DIR / "ml_model_comparison.png"), Inches(0.6), Inches(1.4), width=Inches(7.3))
    add_bullets(s8, 8.1, 1.5, 4.8, 5.2, [
        "Random Forest: 0.9949 ± 0.0052 CV F1; 0.9932 Held-Out Test Acc & Macro-F1 (Winner).",
        "Gradient Boosting: 0.9909 Test Macro-F1.",
        "SVM (RBF): 0.9886 Test Macro-F1.",
        "XGBoost: 0.9862 Test Macro-F1.",
        "K-NN (k=5): 0.9816 Test Macro-F1.",
        "Decision Tree: 0.9794 Test Macro-F1.",
        "Feature engineering ablation slightly dropped RF CV F1 (0.9920), so parsimonious 7 features kept.",
    ], 13)

    # Slide 9: Confusion Matrix & Error Analysis
    s9 = prs.slides.add_slide(blank)
    add_header(s9, "8. Confusion Matrix & Error Analysis", "19 of 22 crops achieve 100% recall; only 3 errors in 440 test samples")
    s9.shapes.add_picture(str(FIG_DIR / "ml_confusion_matrix_best.png"), Inches(0.7), Inches(1.25), width=Inches(6.5))
    add_bullets(s9, 7.5, 1.6, 5.3, 4.8, [
        "Error 1 (Row 789): blackgram predicted as maize (0.560 vs 0.300) — true crop was runner-up.",
        "Error 2 (Row 838): lentil predicted as mothbeans (0.495 vs 0.442) — true crop was runner-up.",
        "Error 3 (Row 83): rice predicted as jute (0.659 vs 0.334) — true crop was runner-up.",
        "Insight: Showing top-3 alternatives and probabilities helps mitigate overlapping pulse/monsoon boundaries.",
    ], 14)

    # Slide 10: Explainability (SHAP & Permutation + OOD)
    s10 = prs.slides.add_slide(blank)
    add_header(s10, "9. Explainable AI: Global SHAP & Permutation Importance", "Transparent feature attribution plus Mahalanobis OOD protection")
    s10.shapes.add_picture(str(FIG_DIR / "ml_feature_importance_shap.png"), Inches(0.7), Inches(1.4), width=Inches(11.8))
    add_bullets(s10, 0.8, 5.7, 11.7, 1.5, [
        "Top drivers: Relative Humidity (mean |SHAP|=0.0325), Potassium (0.0271), Rainfall (0.0259), Nitrogen (0.0254), Phosphorus (0.0245).",
        "Live API computes local per-query SHAP bars and flags inputs exceeding training bounds or 99th-percentile Mahalanobis distance.",
    ], 13)

    # Slide 11: FAO-56 & Mamdani Fuzzy Irrigation Design
    s11 = prs.slides.add_slide(blank)
    add_header(s11, "10. FAO-56–Grounded 27-Rule Mamdani FIS", "Distinguishing urgency (0–100), net ETc deficit (mm/d), and gross depth")
    s11.shapes.add_picture(str(FIG_DIR / "fuzzy_membership_functions.png"), Inches(0.6), Inches(1.35), width=Inches(6.9))
    add_bullets(s11, 7.7, 1.5, 5.1, 5.2, [
        "Step 1: FAO-56 Penman-Monteith computes ET0 from T, RH, wind, and solar radiation.",
        "Step 2: Crop ETc = Kc × ET0 using stage-specific FAO-56 Table 12 values.",
        "Step 3: USDA-SCS effective rainfall Peff yields net deficit max(0, ETc - Peff).",
        "Step 4: 27-rule Mamdani FIS maps (Soil Moisture, Peff, ETc) -> Urgency [0, 100].",
        "Safety: Refuses output when moisture missing; omits gross depth if method efficiency unknown.",
    ], 13.5)

    # Slide 12: Irrigation Formal Verification & Real Telemetry Evaluation
    s12 = prs.slides.add_slide(blank)
    add_header(s12, "11. Fuzzy Verification, NASA POWER & Mendeley IoT Evaluation", "Formal consistency + 2024 Greater Noida simulation + 3,000 IoT sensor logs")
    s12.shapes.add_picture(str(FIG_DIR / "irrigation_fao56_nasa_simulation.png"), Inches(0.6), Inches(1.4), width=Inches(7.1))
    add_bullets(s12, 7.9, 1.5, 5.0, 5.2, [
        "Formal Grid (539 pts): 100.0% rule coverage (all 27 rules fire), repeatable, safe missing/invalid rejection.",
        "Summer Maize (121d NASA POWER): ETc=677.3 mm vs Rain=29.1 mm; Urgency vs depletion r = 0.7738.",
        "Kharif Maize (120d NASA POWER): Rain=760.1 mm vs ETc=366.2 mm; 100.0% trigger agreement (r = 0.7494).",
        "Mendeley IoT (3,000 logs): Motor ON mean urgency = 81.76 vs OFF = 35.11 (93.0% agreement at threshold 55).",
    ], 13)

    # Slide 13: SmartAgri AI Web Platform
    s13 = prs.slides.add_slide(blank)
    add_header(s13, "12. SmartAgri AI Full-Stack Web Application", "Deployment-ready React + TypeScript + FastAPI + SQLite + ReportLab PDF")
    add_bullets(s13, 0.8, 1.5, 11.7, 5.3, [
        "Overview Dashboard: Explains modular workflow, parameters, and scientific guardrails.",
        "Farmer Input Dashboard: Location, Soil (N, P, K, pH, Moisture, TAW), Weather (+ 1-click NASA POWER auto-fill), and Agricultural inputs.",
        "Crop & Irrigation Results: Local SHAP chart, OOD warning banner, top-3 crop alternatives, FAO-56 water balance, and activated fuzzy rule table.",
        "Personalized PDF Export: Downloadable A4 advisory report via ReportLab preserving inputs, rules fired, and limitations.",
        "Research Dashboard: Live model comparison, confusion matrix, SHAP plots, and verification metrics; verified via pytest & Vite production build.",
    ], 15)

    # Slide 14: Limitations, Future Scope & Conclusion
    s14 = prs.slides.add_slide(blank)
    add_header(s14, "13. Limitations, Future Work & Conclusion", "Responsible scientific reporting without unverified field claims")
    add_bullets(s14, 0.8, 1.5, 11.7, 5.3, [
        "Limitations: Crop dataset is balanced/augmented without yield or geo-coordinates; minor Mamdani centroid dips observed; no controlled field-plot trial conducted.",
        "No False Claims: System does not claim proven water savings or crop yield gains prior to field trials, nor does it actuate physical pumps.",
        "Future Work: Integrate regional Soil Health Card data, multi-depth sensor calibration, Takagi-Sugeno consequents, and supervised agronomic field validation.",
        "Conclusion: Delivered a verified, explainable, physics-grounded research project and working full-stack platform.",
    ], 15)

    prs.save(OUT_PPTX)
    print(f"[OK] Saved presentation to {OUT_PPTX}")


if __name__ == "__main__":
    main()
