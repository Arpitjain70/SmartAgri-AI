# Phase 3: Focused Literature Review & Genuine Research Contribution

## 1. Focused Literature Synthesis (Building on Existing Paper + New Verified Studies)

Our review synthesizes 24+ peer-reviewed sources across four thematic streams:

### A. Machine Learning for Crop Recommendation
- **Dey et al. (2024, *Heliyon*, DOI: `10.1016/j.heliyon.2024.e25112`):** Evaluated ML models (Decision Trees, Random Forest, XGBoost, SVM, etc.) for Indian agricultural and horticultural crops under NPK, pH, and three climate variables. Highlighted high benchmark classification accuracy while noting dataset specificity.
- **Afzal et al. (2025, *Scientific Reports*, DOI: `10.1038/s41598-025-88676-z`):** Proposed an optimized Random Forest–XGBoost ensemble incorporating soil attributes, demonstrating the value of comparative benchmarking.
- **Sharafat et al. (2025, *Smart Agricultural Technology*, DOI: `10.1016/j.atech.2025.101263`):** Built an IoT-enabled crop-prediction workflow using 3,300 samples and 22 crop classes with edge deployment considerations.
- **Shams, Gamel, & Talaat (2024, *Neural Computing and Applications*, DOI: `10.1007/s00521-023-09391-2`):** Introduced XAI-CROP using SHAP to overcome black-box opacity in tabular crop recommendation.
- **SPARC / IEEE Xplore (2024, DOI: `10.1109/sparc61891.2024.10829064`):** Applied SHAP and LIME for post-hoc interpretability in ML crop recommendation.
- **Thihlum, Kumar, & Mohanty (2025, *Indian J. Agric. Sci.*, DOI: `10.56093/ijas.v95i11.166636`):** Combined XGBoost with hybrid RF-PSO feature selection and SHAP explainability for regional crop recommendation in Mizoram.

### B. AI & Fuzzy Logic for Irrigation Decisions
- **Alvim et al. (2022, *Engenharia Agrícola*) & Umutoni and Samadi (2024, *Agric. Water Manage.*, DOI: `10.1016/j.agwat.2024.108710`):** Systematic reviews identifying data availability, uncertainty reporting, and lack of standardized evaluation across ML/fuzzy irrigation studies.
- **Navarro-Hellín et al. (2016), Mohapatra et al. (2018), Perea et al. (2021):** Combined regression/neural estimators with fuzzy/neuro-fuzzy inference for citrus, notifications, and irrigation depth forecasting.
- **Touati et al. (2013), Li et al. (2019), De Souza et al. (2020), Neugebauer et al. (2023, *Scientific Reports*), Bukhari et al. (2024, *IEEE IoT J.*):** Demonstrated fuzzy irrigation control across alfalfa, sweet pepper, and simulation testbeds; Neugebauer et al. specifically showed high sensitivity to sensor depth and membership-function design.
- **Allen et al. (1998, FAO Irrigation & Drainage Paper 56):** Established the global physical standard for reference evapotranspiration ($ET_0$, Penman-Monteith) and crop coefficients ($K_c$) to compute crop water requirements ($ET_c = K_c \times ET_0$).

### C. Integrated Crop + Irrigation Platforms
- **Patil et al. (2023), Palakshappa et al. (2024), Saha et al. (2025, *PLOS ONE*):** Proposed combined crop selection and irrigation platforms using ML, IoT, and/or Mamdani fuzzy logic. **Crucially**, these prior studies show that combining crop prediction and fuzzy irrigation is *not novel by itself*.

---

## 2. Critical Limitations Remaining in Literature
1. **Conflation of Metrics & Agronomic Reality:** Many papers report 98–99% accuracy on balanced benchmark datasets (e.g., Kaggle's 2,200-row dataset) as proof of "optimal farming," ignoring out-of-distribution (OOD) inputs, feature collinearity, and lack of yield/economic data.
2. **Physics-Disconnected Fuzzy Rules:** Many Mamdani fuzzy irrigation prototypes invent arbitrary temperature/humidity thresholds without computing FAO-56 Penman-Monteith $ET_0$, stage-specific $K_c$, or effective rainfall, and they frequently conflate a unitless fuzzy score with litres or watering minutes.
3. **Opaque Fuzzy Verification:** Published fuzzy systems rarely report quantitative rule-coverage maps, boundary-continuity profiles, monotonicity proofs, or missing-input safety behavior.
4. **Data Leakage & Unclear Provenance:** Cross-dataset joins or undocumented preprocessing pipelines blur measured sensor values, satellite reanalysis (NASA POWER), ML predictions, and rule-based outputs.

---

## 3. Measurable Research Contributions of This Project
Without falsely claiming to be "the first" ML+Fuzzy agriculture system, our work makes **four concrete, verifiable, and reproducible contributions**:

1. **Leakage-Controlled Multi-Model Crop Benchmarking with Explainability & OOD Guardrails:**
   Evaluates 6 classifiers (Decision Tree, Random Forest, SVM-RBF, Gradient Boosting, XGBoost, and Logistic Regression/KNN baseline) on the 2,200-sample dataset under strict held-out stratified splits and 5-fold CV, adding **SHAP local/global attributions** and **Mahalanobis/IQR out-of-distribution detection** to flag inputs outside training support.
2. **Physics-Grounded Hybrid Irrigation Engine (FAO-56 + Mamdani FIS):**
   Computes daily reference evapotranspiration ($ET_0$) from NASA POWER or user meteorology using the **FAO-56 Penman-Monteith** equation, multiplies by stage-specific **FAO-56 Table 12 $K_c$** for all 22 supported crops ($ET_c = K_c \times ET_0$), adjusts for **USDA-SCS effective rainfall**, and passes normalized soil moisture, rainfall deficit, atmospheric demand ($ET_c$), and crop stage sensitivity into an explicit **27-rule Mamdani FIS**—strictly separating *irrigation urgency (0–100)*, *net crop water requirement (mm/day)*, and *efficiency-adjusted gross application* (computed only when soil-water capacity and method efficiency are provided).
3. **Formal Fuzzy Verification & Multi-Source Baseline Comparison:**
   Implements and executes an automated verification suite testing **100% rule coverage**, **boundary transitions**, **monotonicity** across soil moisture and $ET_c$ sweeps, **repeatability**, **missing-input fail-safes**, **agreement against a daily FAO-56 soil-water balance simulation** using real NASA POWER data, and **empirical cross-check against the Mendeley IoT Motor On/Off dataset (`10.17632/fpdwmm7nrb.1`)**.
4. **Provenance-Aware Open-Source Web Platform (`SmartAgri AI`):**
   Delivers a modular FastAPI + React/TypeScript web platform where every displayed number carries an explicit provenance tag (User Input, NASA POWER API, ML Classifier, FAO-56 Physics, or Mamdani FIS), accompanied by automated PDF reporting and an interactive Research & Model Dashboard.
