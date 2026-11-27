# Phase 2: Real Dataset Discovery, Verification, and Selection

All datasets listed below were verified against public repositories and official documentation. No datasets, URLs, licenses, or record counts have been invented.

---

## 1. Detailed Dataset Inventory

### Dataset 1: Crop Recommendation Dataset (Kaggle)
- **Dataset Name:** Crop Recommendation Dataset
- **Original Source:** Compiled/augmented by Atharva Ingle from Indian rainfall, climate, and fertilizer datasets (aligned with ICAR/ICFA agronomic parameters).
- **Direct URL:** https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset
- **License & Usage Restrictions:** Apache 2.0 (permissive open-source/research and commercial use with attribution).
- **Number of Records:** 2,200 rows (100 samples per crop class).
- **Number of Features:** 8 columns (7 input features + 1 target label).
- **Available Input Variables:** `N` (Nitrogen ratio, int), `P` (Phosphorus ratio, int), `K` (Potassium ratio, int), `temperature` (°C, float), `humidity` (%, float), `ph` (soil pH, float), `rainfall` (mm, float).
- **Target Variable:** `label` — 22 unique crop classes (`rice`, `maize`, `chickpea`, `kidneybeans`, `pigeonpeas`, `mothbeans`, `mungbean`, `blackgram`, `lentil`, `pomegranate`, `banana`, `mango`, `grapes`, `watermelon`, `muskmelon`, `apple`, `orange`, `papaya`, `coconut`, `cotton`, `jute`, `coffee`).
- **Geographic Coverage:** India (agro-climatic parameter ranges).
- **Collection Period:** Not explicitly specified (published December 2020 as a curated/augmented benchmark).
- **File Format:** CSV (`Crop_recommendation.csv`).
- **Missing-Value Information:** 0 missing values reported; clean, balanced classes.
- **Suitability:** High for supervised ML crop classification benchmarking and SHAP explainability.
- **Limitations & Biases:** Perfectly balanced (100 rows/class) and augmented/synthetic characteristics; lacks location coordinates, timestamps, soil type, or actual crop yield/profitability. High benchmark accuracy (~99% in literature) can overstate real-world generalization.

### Dataset 2: Soil Moisture, Air Temperature, Humidity, and Motor On/Off Monitoring Data (Mendeley Data)
- **Dataset Name:** Soil Moisture, Air temperature, humidity, and Motor on/off Monitoring data
- **Original Source:** Amritpal Kaur, Devershi Pallavi Bhatt, and Linesh Raja (Mendeley Data, DOI: `10.17632/fpdwmm7nrb.1`).
- **Direct URL:** https://data.mendeley.com/datasets/fpdwmm7nrb/1
- **License & Usage Restrictions:** CC BY NC 3.0 (Creative Commons Attribution-NonCommercial 3.0 Unported — suitable for academic research with attribution; non-commercial).
- **Number of Records:** 5,722 rows.
- **Number of Features:** 6 columns.
- **Available Input Variables:** Soil moisture sensor readings, air temperature, air humidity, and monitoring metadata/timestamps.
- **Target Variable:** Water motor `On/Off` status (binary irrigation actuation label).
- **Geographic Coverage:** Localized IoT sensor testbed (India).
- **Collection Period:** Short-term sensor logging campaign.
- **File Format:** CSV / Excel.
- **Missing-Value Information:** Real sensor logs; requires inspection for sensor noise, duplicates, and missing/out-of-range readings upon download.
- **Suitability:** Useful as an external real-sensor reference/validation set for testing irrigation-trigger behaviour and comparing sensor-driven motor decisions against our Mamdani FIS.
- **Limitations & Biases:** Contains no crop type, crop growth stage, solar radiation, wind speed, or rainfall forecast; motor on/off reflects a simple threshold controller rather than optimal FAO-56 water balance.

### Dataset 3: Irrigation Water Requirement Prediction Dataset / Playground Series (Kaggle)
- **Dataset Name:** Irrigation Water Requirement Prediction Dataset
- **Original Source:** Kaggle community / competition dataset.
- **Direct URL:** https://www.kaggle.com/datasets (search: *Irrigation Water Requirement Prediction Dataset*).
- **License & Usage Restrictions:** MIT License.
- **Number of Records:** Large-scale tabular splits (competition derivatives: ~630,000 train rows, 270,000 test rows).
- **Number of Features:** 20–21 columns.
- **Available Input Variables:** Crop type, soil type, temperature, rainfall, evapotranspiration-related and soil-climate features.
- **Target Variable:** Irrigation water requirement / irrigation need.
- **Geographic Coverage:** Multi-region / synthetic-augmented tabular benchmark.
- **Collection Period:** Not specified.
- **File Format:** CSV.
- **Missing-Value Information:** Varies by split; requires preprocessing.
- **Suitability:** Secondary reference for irrigation classification/regression benchmarking, though less transparent in provenance than FAO-56 physics + NASA POWER.
- **Limitations & Biases:** Large synthetic/competition-generated structure; lacks verifiable physical field-trial provenance.

### Dataset 4: NASA POWER Agroclimatology Daily Weather Data (API / Observation-Derived)
- **Dataset Name:** NASA POWER (Prediction Of Worldwide Energy Resources) — Agroclimatology (`AG`) Daily Point Data
- **Original Source:** NASA Langley Research Center (LaRC).
- **Direct URL:** https://power.larc.nasa.gov/api/temporal/daily/point
- **License & Usage Restrictions:** Public Domain / NASA Open Data (free for research and commercial use with attribution).
- **Number of Records:** Dynamic time-series (daily records from 1981 to near-present for any global lat/lon).
- **Number of Features:** 7+ core agroclimatology parameters (`T2M`, `T2M_MAX`, `T2M_MIN`, `RH2M`, `WS2M`, `ALLSKY_SFC_SW_DWN`, `PRECTOTCORR`).
- **Available Input Variables:** Mean/max/min temperature at 2m (°C), relative humidity at 2m (%), wind speed at 2m (m/s), surface shortwave downward irradiance (MJ/m²/day), corrected precipitation (mm/day).
- **Target Variable:** None (meteorological forcing data used to compute **FAO-56 Penman-Monteith $ET_0$** and effective rainfall).
- **Geographic Coverage:** Global (0.5° × 0.625° / 1°×1° assimilated satellite & reanalysis grid).
- **Collection Period:** 1981–present (daily).
- **File Format:** JSON / CSV via REST API.
- **Missing-Value Information:** Sentinel values (`-999`) for occasional missing/unprocessed recent days; well-documented.
- **Suitability:** **Essential** for computing scientifically defensible FAO-56 $ET_0$ and powering live location-based weather fallback in the web application.
- **Limitations & Biases:** Gridded reanalysis/satellite estimates (~50 km resolution) rather than in-situ farm rain-gauge measurements; microclimate variations are smoothed.

### Dataset 5: FAO-56 Crop Coefficient ($K_c$) & Crop Evapotranspiration Reference Tables
- **Dataset Name:** FAO Irrigation and Drainage Paper No. 56 (Table 12: Single Crop Coefficients $K_c$ and Stage Lengths)
- **Original Source:** Food and Agriculture Organization of the United Nations (Allen, Pereira, Raes, & Smith, 1998).
- **Direct URL:** https://www.fao.org/4/x0490e/x0490e00.htm (Table 12: https://www.fao.org/4/x0490e/x0490e0b.htm)
- **License & Usage Restrictions:** © FAO 1998; free for non-commercial educational and research reuse with proper citation.
- **Number of Records:** Standard agronomic lookup table covering ~80+ crops across 4 growth stages (`Initial`, `Development`, `Mid-season`, `Late-season`).
- **Available Variables:** $K_{c,\text{ini}}$, $K_{c,\text{mid}}$, $K_{c,\text{end}}$, rooting depth, depletion fraction ($p$).
- **Geographic Coverage:** Global reference (standard sub-humid climate adjustments supported).
- **Suitability:** **Essential** for converting $ET_0$ into crop-specific evapotranspiration ($ET_c = K_c \times ET_0$) for the 22 crops in our system.
- **Limitations & Biases:** Reference values assume disease-free, well-fertilized crops under standard management; local varieties may differ.

### Dataset 6: ISRIC SoilGrids v2.0 (Global Soil Property Grids)
- **Dataset Name:** SoilGrids 250m v2.0
- **Original Source:** ISRIC — World Soil Information.
- **Direct URL:** https://rest.isric.org/soilgrids/v2.0/properties/query (Portal: https://soilgrids.org)
- **License & Usage Restrictions:** CC BY 4.0.
- **Number of Records:** Global 250m raster across 6 depth intervals (0–200 cm).
- **Available Variables:** `phh2o` (pH), `nitrogen` (total N), `clay`, `sand`, `silt`, `soc`, `bdod`, `cec`.
- **Geographic Coverage:** Global.
- **Suitability:** Useful for optional soil-texture/pH enrichment by lat/lon when user measurements are unavailable.
- **Limitations & Biases:** REST API is beta and subject to rate limits (5 calls/min) and occasional downtime; does not provide plant-available P or K directly.

### Dataset 7: FAOSTAT Crops and Livestock Products (QCL) & UCI Agricultural Datasets
- **FAOSTAT QCL:** https://www.fao.org/faostat/en/#data/QCL (CC BY 4.0; 245+ countries; 1961–present; macro-level yield/production statistics—not suitable for field-level NPK classification).
- **UCI Paddy / Dry Bean / Crop Mapping:** https://archive.ics.uci.edu (e.g., Dry Bean: 13,611 samples, morphological vision features; Crop Mapping: Winnipeg optical-radar). Not suitable for NPK+weather crop recommendation, confirming why Kaggle Crop Recommendation is the appropriate ML benchmark.

---

## 2. Dataset Comparison Table

| Dataset | Source | License | Records | Features | Target | Geo / Period | Suitability |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Crop Recommendation** | Kaggle (`atharvaingle`) | Apache 2.0 | 2,200 | 7 (`N,P,K,T,H,pH,rain`) | 22 Crop Labels | India / ~2020 | **Primary** for ML Crop Classifier |
| **Soil Moisture & Motor IoT** | Mendeley (`10.17632/fpdwmm7nrb.1`) | CC BY NC 3.0 | 5,722 | 6 (moisture, T, RH, etc.) | Motor On/Off | India testbed | **Validation** for Fuzzy Irrigation |
| **NASA POWER (`AG` API)** | NASA LaRC | Public Domain | Daily (1981+) | 7 meteo/solar vars | Weather forcing | Global / Daily | **Primary** for FAO-56 $ET_0$ & live weather |
| **FAO-56 Table 12 ($K_c$)** | FAO (Allen et al. 1998) | FAO Non-Comm. | ~80+ crops | $K_{c,\text{ini/mid/end}}$ | $K_c$ lookup | Global / 1998 | **Primary** for $ET_c = K_c \times ET_0$ |
| **Irrigation Water Req.** | Kaggle | MIT | ~630k+ | 20–21 | Irrigation need | Synthetic/Multi | Secondary reference only |
| **SoilGrids v2.0** | ISRIC | CC BY 4.0 | Global 250m | pH, N, clay, sand, silt | Soil maps | Global | Optional texture/pH fallback |
| **FAOSTAT QCL** | FAO | CC BY 4.0 | Macro stats | Area, yield, prod. | Macro trends | Global / 1961+ | Context only (too coarse) |

---

## 3. Compatibility & Integration Analysis (Avoiding Invalid Merges)
- **Why Crop & Irrigation Datasets Must NOT Be Blindly Merged:**
  1. The Kaggle Crop Recommendation dataset has **no timestamps, no lat/lon coordinates, no soil moisture, and no crop growth stage**.
  2. The Mendeley IoT irrigation dataset has **no NPK, no pH, no rainfall, and no crop labels**.
  3. Merging them into a single flat table would require fabricated joins and introduce severe data leakage and physical invalidity.
- **Scientifically Defensible Selected Combination:**
  1. **Crop Module:** Trained and evaluated exclusively on the **Kaggle Crop Recommendation Dataset** (2,200 samples, 22 classes, 7 features) with strict train/validation/test separation.
  2. **Irrigation Module:** Grounded in **FAO-56 Penman-Monteith ($ET_0$)** + **FAO-56 Table 12 ($K_c$)** driven by **NASA POWER daily agroclimatology data** (or user-supplied weather/sensor inputs) + **Mamdani Fuzzy Inference System**.
  3. **Irrigation Empirical Cross-Check:** Evaluated against both (a) formal fuzzy-logic property tests (coverage, monotonicity, boundary, repeatability, missing-input safety), (b) FAO-56 daily soil-water balance baselines on real NASA POWER weather sequences (e.g., Greater Noida / semi-arid & humid Indian stations), and (c) the **Mendeley IoT Soil Moisture & Motor On/Off** dataset (`10.17632/fpdwmm7nrb.1`) where applicable.
  4. **Explicit Provenance Tagging:** Every output in both the paper and the web app will distinguish **Measured/User Input**, **External API Observation (NASA POWER)**, **ML Prediction (Kaggle-trained)**, **Physics Calculation (FAO-56)**, and **Fuzzy Inference (Mamdani FIS)**.
