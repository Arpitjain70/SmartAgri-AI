# Data Dictionary & Provenance Guide

## 1. Crop Recommendation Dataset (`data/raw/Crop_recommendation.csv`)
- **Source:** Atharva Ingle / Kaggle (`https://www.kaggle.com/datasets/atharvaingle/crop-recommendation-dataset`), Apache 2.0.
- **Dimensions:** 2,200 rows × 8 columns; 0 missing values; 0 duplicate rows; 22 classes (100 rows each).

| Column | Unit | Observed Min | Observed Max | Mean ± SD | Role |
| :--- | :--- | :---: | :---: | :---: | :--- |
| `N` | ratio / index | 0.0 | 140.0 | 50.55 ± 36.92 | Input |
| `P` | ratio / index | 5.0 | 145.0 | 53.36 ± 32.99 | Input |
| `K` | ratio / index | 5.0 | 205.0 | 48.15 ± 50.65 | Input |
| `temperature` | °C | 8.83 | 43.68 | 25.62 ± 5.06 | Input |
| `humidity` | % | 14.26 | 99.98 | 71.48 ± 22.26 | Input |
| `ph` | pH units | 3.50 | 9.94 | 6.47 ± 0.77 | Input |
| `rainfall` | mm | 20.21 | 298.56 | 103.46 ± 54.96 | Input |
| `label` | categorical (22) | — | — | 100 per crop | Target |

## 2. NASA POWER Agroclimatology Daily Data (`data/raw/nasa_power_*.csv`)
- **Source:** NASA LaRC POWER API (`https://power.larc.nasa.gov/api/temporal/daily/point`), Public Domain.
- **Stations Downloaded:** Greater Noida (`28.4744°N, 77.5040°E`, 366 days of 2024) and Pune (`18.5204°N, 73.8567°E`, 366 days of 2024).
- **Columns:** `date`, `T2M` (°C), `T2M_MAX` (°C), `T2M_MIN` (°C), `RH2M` (%), `WS2M` (m/s), `ALLSKY_SFC_SW_DWN` (MJ/m²/day), `PRECTOTCORR` (mm/day).

## 3. Mendeley IoT Soil Moisture & Water Motor Dataset (`data/raw/mendeley_*.csv`)
- **Source:** Kaur, Bhatt, & Raja, Mendeley Data (`10.17632/fpdwmm7nrb.1`), CC BY NC 3.0.
- **Verified File:** 3,000 rows (`Soil Moisture, Air Temperature and humidity, and Water Motor onoff Monitor data.AmritpalKaur.csv`), 0 missing values in core sensor fields, pump ON rate 52.3%.
- **Role:** External empirical cross-check for Mamdani FIS urgency discrimination (not merged with crop classification).
