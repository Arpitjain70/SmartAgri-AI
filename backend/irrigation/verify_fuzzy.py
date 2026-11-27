"""
Phase 5 & 9: Formal Verification, FAO-56 Soil-Water Balance Baseline Comparison,
and Mendeley IoT Cross-Check for the Mamdani Fuzzy Irrigation Subsystem.
"""
from __future__ import annotations
import json
import sys
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.services.fao56_service import (
    compute_effective_rainfall_daily,
    compute_et0_penman_monteith,
    evaluate_fao56_water_requirement,
    get_crop_kc,
)
from app.services.fuzzy_service import MamdaniIrrigationFIS

ART_DIR = ROOT / "backend" / "irrigation" / "artifacts"
PAPER_FIG_DIR = ROOT / "paper" / "figures"
ART_DIR.mkdir(parents=True, exist_ok=True)
PAPER_FIG_DIR.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.size": 10, "axes.titlesize": 11, "figure.dpi": 220})


def save_fig(fig: plt.Figure, name: str) -> None:
    fig.savefig(ART_DIR / name, bbox_inches="tight", dpi=220)
    fig.savefig(PAPER_FIG_DIR / name, bbox_inches="tight", dpi=220)
    plt.close(fig)


def plot_membership_functions(fis: MamdaniIrrigationFIS) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(11, 7.2))
    # Soil Moisture
    for k, c in [("Low", "#d62828"), ("Medium", "#f77f00"), ("High", "#2d6a4f")]:
        axes[0, 0].plot(fis.u_sm, fis.soil_moisture[k].mf, label=k, lw=2, color=c)
    axes[0, 0].set_title("Soil Moisture Membership Functions (%)")
    axes[0, 0].set_xlabel("Relative Soil Moisture (%)")
    axes[0, 0].set_ylabel("Membership μ")
    axes[0, 0].legend()
    axes[0, 0].grid(alpha=0.25)

    # Effective Rainfall
    for k, c in [("Low", "#d62828"), ("Medium", "#457b9d"), ("High", "#1d3557")]:
        axes[0, 1].plot(fis.u_rain, fis.effective_rainfall[k].mf, label=k, lw=2, color=c)
    axes[0, 1].set_title("Effective Rainfall Membership Functions (mm/day)")
    axes[0, 1].set_xlabel("Effective Rainfall (mm/day)")
    axes[0, 1].set_ylabel("Membership μ")
    axes[0, 1].legend()
    axes[0, 1].grid(alpha=0.25)

    # ETc Demand
    for k, c in [("Low", "#2a9d8f"), ("Medium", "#e9c46a"), ("High", "#e76f51")]:
        axes[1, 0].plot(fis.u_etc, fis.etc_demand[k].mf, label=k, lw=2, color=c)
    axes[1, 0].set_title("Crop Water Demand ETc Membership Functions (mm/day)")
    axes[1, 0].set_xlabel("Crop Evapotranspiration ETc (mm/day)")
    axes[1, 0].set_ylabel("Membership μ")
    axes[1, 0].legend()
    axes[1, 0].grid(alpha=0.25)

    # Output Urgency
    for k, c in [("Very_Low", "#2d6a4f"), ("Low", "#52b788"), ("Moderate", "#f4a261"), ("High", "#e76f51"), ("Critical", "#9b2226")]:
        axes[1, 1].plot(fis.u_urg, fis.urgency[k].mf, label=k.replace("_", " "), lw=2, color=c)
    axes[1, 1].set_title("Irrigation Urgency Output Functions (0–100)")
    axes[1, 1].set_xlabel("Urgency Index")
    axes[1, 1].set_ylabel("Membership μ")
    axes[1, 1].legend(fontsize=8)
    axes[1, 1].grid(alpha=0.25)

    fig.tight_layout()
    save_fig(fig, "fuzzy_membership_functions.png")


def verify_formal_properties(fis: MamdaniIrrigationFIS) -> dict:
    # 1. Rule coverage across 11 x 7 x 7 = 539 grid points
    sm_grid = np.linspace(0, 100, 11)
    rain_grid = np.linspace(0, 30, 7)
    etc_grid = np.linspace(0, 12, 7)
    zero_rule_points = 0
    total_points = 0
    rules_ever_fired = set()
    for sm in sm_grid:
        for rn in rain_grid:
            for et in etc_grid:
                total_points += 1
                res = fis.evaluate(float(sm), float(rn), float(et))
                if res["total_rules_fired"] == 0:
                    zero_rule_points += 1
                for ar in res["activated_rules"]:
                    rules_ever_fired.add(ar["rule_id"])

    # 2. Boundary behavior & smoothness (sweep soil moisture 0..100 at rain=2, etc=6)
    sm_sweep = np.linspace(0, 100, 101)
    urg_vs_sm = [fis.evaluate(float(s), 2.0, 6.0)["urgency_score"] for s in sm_sweep]
    max_step_sm = float(np.max(np.abs(np.diff(urg_vs_sm))))

    # 3. Monotonicity checks
    # 3a. Non-increasing urgency as soil moisture increases (fixed rain, etc)
    sm_mono_violations = 0
    for rn in [0.0, 5.0, 15.0, 25.0]:
        for et in [1.0, 5.5, 10.0]:
            vals = [fis.evaluate(float(s), rn, et)["urgency_score"] for s in np.linspace(0, 100, 21)]
            for a, b in zip(vals, vals[1:]):
                if b > a + 0.25:  # small centroid discretization tolerance
                    sm_mono_violations += 1

    # 3b. Non-decreasing urgency as ETc increases (fixed sm, rain)
    etc_mono_violations = 0
    for sm in [15.0, 50.0, 85.0]:
        for rn in [1.0, 12.0, 24.0]:
            vals = [fis.evaluate(sm, rn, float(e))["urgency_score"] for e in np.linspace(0, 12, 25)]
            for a, b in zip(vals, vals[1:]):
                if b < a - 0.25:
                    etc_mono_violations += 1

    # 4. Repeatability
    r1 = fis.evaluate(32.5, 4.0, 6.8)
    r2 = fis.evaluate(32.5, 4.0, 6.8)
    repeatable = r1["urgency_score"] == r2["urgency_score"] and r1["urgency_category"] == r2["urgency_category"]

    # 5. Missing and invalid input safety
    missing_res = fis.evaluate(None, 5.0, 4.0)
    neg_sm_res = fis.evaluate(-5.0, 5.0, 4.0)
    over_sm_res = fis.evaluate(120.0, 5.0, 4.0)

    # Plot surface / monotonicity slice
    fig, ax = plt.subplots(figsize=(8.2, 4.6))
    for etc_val, col, lbl in [(2.0, "#2a9d8f", "ETc = 2.0 mm/d (Low)"), (5.5, "#e9c46a", "ETc = 5.5 mm/d (Med)"), (9.5, "#d62828", "ETc = 9.5 mm/d (High)")]:
        ys = [fis.evaluate(float(s), 2.0, etc_val)["urgency_score"] for s in sm_sweep]
        ax.plot(sm_sweep, ys, lw=2.2, color=col, label=lbl)
    ax.set_xlabel("Relative Soil Moisture (%)")
    ax.set_ylabel("Defuzzified Irrigation Urgency (0–100)")
    ax.set_title("Mamdani FIS Boundary & Monotonicity Response (Effective Rainfall = 2.0 mm/day)")
    ax.legend()
    ax.grid(alpha=0.25)
    fig.tight_layout()
    save_fig(fig, "fuzzy_monotonicity_response.png")

    return {
        "grid_points_tested": total_points,
        "zero_rule_points": zero_rule_points,
        "rule_coverage_pct": round(100.0 * (total_points - zero_rule_points) / total_points, 2),
        "unique_rules_activated_count": len(rules_ever_fired),
        "total_defined_rules": len(fis.rules),
        "max_1pct_moisture_step_jump": round(max_step_sm, 3),
        "soil_moisture_monotonicity_violations": sm_mono_violations,
        "etc_monotonicity_violations": etc_mono_violations,
        "repeatability_passed": repeatable,
        "missing_input_handled_safely": missing_res["status"] == "insufficient_data",
        "invalid_input_handled_safely": (
            neg_sm_res["status"] == "invalid_input" and over_sm_res["status"] == "invalid_input"
        ),
    }


def run_nasa_fao56_baseline_simulation(fis: MamdaniIrrigationFIS) -> dict:
    """
    Simulate two contrasting 120-day Maize seasons using REAL NASA POWER meteorological data:
    1) Dry Pre-Monsoon / Summer (2024-02-15 to 2024-06-14) at Greater Noida (water-deficit regime)
    2) Kharif Monsoon (2024-06-15 to 2024-10-12) at Greater Noida (rain-abundant regime)
    Compare Mamdani FIS urgency (threshold >= 55 -> irrigate) against a standard
    FAO-56 soil-water balance trigger (when root-zone depletion >= RAW).
    """
    gn_path = ROOT / "data" / "raw" / "nasa_power_greater_noida_20240101_20241231.csv"
    df = pd.read_csv(gn_path)
    df["date_dt"] = pd.to_datetime(df["date"].astype(str), format="%Y%m%d")

    def simulate_window(start_date: str, end_date: str, label: str) -> tuple[dict, pd.DataFrame]:
        season = df[(df["date_dt"] >= start_date) & (df["date_dt"] <= end_date)].reset_index(drop=True)
        # Soil assumptions: Loam soil (TAW = 150 mm/m), root depth = 1.0 m -> TAW = 150 mm, p = 0.55 -> RAW = 82.5 mm
        taw = 150.0
        raw = 150.0 * 0.55
        depletion = 40.0

        records = []
        for day_idx, row in season.iterrows():
            if day_idx < 20:
                stage = "initial"
            elif day_idx < 55:
                stage = "development"
            elif day_idx < 95:
                stage = "mid_season"
            else:
                stage = "late_season"

            doy = int(row["date_dt"].day_of_year)
            res_fao = evaluate_fao56_water_requirement(
                t_mean_c=float(row["T2M"]),
                t_max_c=float(row["T2M_MAX"]),
                t_min_c=float(row["T2M_MIN"]),
                rh_mean_pct=float(row["RH2M"]),
                wind_speed_2m_ms=float(row["WS2M"]),
                solar_rad_mj_m2_day=float(row["ALLSKY_SFC_SW_DWN"]),
                rainfall_mm_day=float(row["PRECTOTCORR"]),
                crop_name="maize",
                growth_stage=stage,
                latitude_deg=28.4744,
                day_of_year=doy,
                irrigation_method="drip",
            )
            peff = res_fao.effective_rainfall_mm_day
            etc = res_fao.etc_mm_day

            depletion = max(0.0, min(taw, depletion + etc - peff))
            rel_sm_pct = max(0.0, min(100.0, 100.0 * (1.0 - depletion / taw)))
            fis_res = fis.evaluate(rel_sm_pct, peff, etc)

            fao_trigger = depletion >= raw
            fis_trigger = fis_res["urgency_score"] >= 55.0

            applied_mm = 0.0
            if fao_trigger:
                applied_mm = depletion
                depletion = 0.0

            records.append({
                "day": day_idx + 1,
                "date": row["date_dt"].strftime("%Y-%m-%d"),
                "stage": stage,
                "t2m": float(row["T2M"]),
                "rain_mm": float(row["PRECTOTCORR"]),
                "peff_mm": peff,
                "et0_mm": res_fao.et0_mm_day,
                "etc_mm": etc,
                "rel_soil_moisture_pct": round(rel_sm_pct, 2),
                "urgency_score": fis_res["urgency_score"],
                "fao_trigger": bool(fao_trigger),
                "fis_trigger": bool(fis_trigger),
                "applied_mm_fao_sim": round(applied_mm, 2),
            })

        sim_df = pd.DataFrame(records)
        agreement = float((sim_df["fao_trigger"] == sim_df["fis_trigger"]).mean())
        corr_urgency_sm = float(sim_df["urgency_score"].corr(-sim_df["rel_soil_moisture_pct"]))
        stats = {
            "regime": label,
            "station": "Greater Noida, India (28.4744 N, 77.5040 E)",
            "weather_source": f"NASA POWER Daily Agroclimatology ({start_date} to {end_date})",
            "days_simulated": int(len(sim_df)),
            "mean_et0_mm_day": round(float(sim_df["et0_mm"].mean()), 3),
            "mean_etc_mm_day": round(float(sim_df["etc_mm"].mean()), 3),
            "total_rainfall_mm": round(float(sim_df["rain_mm"].sum()), 2),
            "total_etc_mm": round(float(sim_df["etc_mm"].sum()), 2),
            "total_applied_irrigation_mm_fao": round(float(sim_df["applied_mm_fao_sim"].sum()), 2),
            "fao_raw_trigger_days": int(sim_df["fao_trigger"].sum()),
            "fis_advisory_trigger_days": int(sim_df["fis_trigger"].sum()),
            "binary_trigger_agreement_pct": round(agreement * 100.0, 2),
            "urgency_vs_depletion_pearson_r": round(corr_urgency_sm, 4),
        }
        return stats, sim_df

    dry_stats, dry_df = simulate_window("2024-02-15", "2024-06-14", "Dry Pre-Monsoon / Summer")
    wet_stats, wet_df = simulate_window("2024-06-15", "2024-10-12", "Kharif Monsoon")
    dry_df.to_csv(ART_DIR / "nasa_greater_noida_summer_sim.csv", index=False)
    wet_df.to_csv(ART_DIR / "nasa_greater_noida_maize_sim.csv", index=False)

    # Plot both contrasting regimes
    fig, axes = plt.subplots(2, 1, figsize=(11, 6.8), sharex=True)
    axes[0].plot(dry_df["day"], dry_df["et0_mm"], label="Summer ET0 (mm/d)", color="#457b9d", lw=1.5)
    axes[0].plot(dry_df["day"], dry_df["etc_mm"], label="Summer Maize ETc (mm/d)", color="#e76f51", lw=1.8)
    axes[0].bar(dry_df["day"], dry_df["peff_mm"], label="Effective Rainfall (mm/d)", color="#90be6d", alpha=0.65)
    axes[0].set_ylabel("mm / day")
    axes[0].set_title("Dry Summer Maize FAO-56 Water Balance (NASA POWER Greater Noida, Feb–Jun 2024)")
    axes[0].legend(loc="upper left", fontsize=8)
    axes[0].grid(alpha=0.2)

    axes[1].plot(dry_df["day"], dry_df["rel_soil_moisture_pct"], label="Simulated Soil Moisture (%)", color="#2d6a4f", lw=1.8)
    axes[1].plot(dry_df["day"], dry_df["urgency_score"], label="Mamdani FIS Urgency (0–100)", color="#d62828", lw=1.8, linestyle="--")
    trig_days = dry_df[dry_df["fao_trigger"]]["day"]
    axes[1].scatter(trig_days, [55.0] * len(trig_days), color="#1d3557", zorder=5, s=40, label="FAO-56 RAW Irrigation Trigger")
    axes[1].axhline(55.0, color="#6c757d", linestyle=":", label="FIS Advisory Threshold (55)")
    axes[1].set_xlabel("Days After Sowing (Feb 15 – Jun 14, 2024)")
    axes[1].set_ylabel("% / Score")
    axes[1].legend(loc="upper left", fontsize=8)
    axes[1].grid(alpha=0.2)
    fig.tight_layout()
    save_fig(fig, "irrigation_fao56_nasa_simulation.png")

    return {
        "dry_summer_regime": dry_stats,
        "kharif_monsoon_regime": wet_stats,
    }


def evaluate_mendeley_iot_reference(fis: MamdaniIrrigationFIS) -> dict:
    """Cross-check FIS against real IoT sensor logs from Mendeley (10.17632/fpdwmm7nrb.1) if downloaded."""
    raw_dir = ROOT / "data" / "raw"
    candidates = sorted(raw_dir.glob("mendeley_*"))
    if not candidates:
        return {"status": "not_available", "reason": "No Mendeley files downloaded."}

    target = None
    for p in candidates:
        if p.suffix.lower() in (".csv", ".xlsx", ".xls"):
            target = p
            break
    if target is None:
        return {"status": "not_available", "reason": "No tabular Mendeley file found."}

    df = pd.read_csv(target) if target.suffix.lower() == ".csv" else pd.read_excel(target)
    cols_lower = {c.lower().strip(): c for c in df.columns}
    # Inspect schema flexibly
    sm_col = next((v for k, v in cols_lower.items() if "moisture" in k or "soil" in k), None)
    temp_col = next((v for k, v in cols_lower.items() if "temp" in k), None)
    hum_col = next((v for k, v in cols_lower.items() if "hum" in k), None)
    pump_col = next((v for k, v in cols_lower.items() if "motor" in k or "pump" in k or "status" in k or "on" in k), None)

    if not (sm_col and temp_col and hum_col and pump_col):
        return {
            "status": "schema_mismatch",
            "file": target.name,
            "columns": list(df.columns),
            "rows": int(len(df)),
        }

    sub = df[[sm_col, temp_col, hum_col, pump_col]].dropna().copy()
    # Normalize soil moisture if raw ADC or inverted sensor values vs percentage
    sm_vals = pd.to_numeric(sub[sm_col], errors="coerce")
    t_vals = pd.to_numeric(sub[temp_col], errors="coerce")
    h_vals = pd.to_numeric(sub[hum_col], errors="coerce")
    pump_raw = sub[pump_col].astype(str).str.strip().str.lower()
    pump_on = pump_raw.isin(["1", "on", "true", "yes", "1.0"])

    valid_mask = sm_vals.notna() & t_vals.notna() & h_vals.notna()
    sm_vals = sm_vals[valid_mask]
    t_vals = t_vals[valid_mask]
    h_vals = h_vals[valid_mask]
    pump_on = pump_on[valid_mask]

    sm_min, sm_max = float(sm_vals.min()), float(sm_vals.max())
    # If values exceed 100 (e.g., 10-bit ADC 0..1023 where higher = drier or wetter), check correlation with pump_on
    corr_raw = float(np.corrcoef(sm_vals, pump_on.astype(float))[0, 1]) if len(sm_vals) > 2 else 0.0
    if sm_max > 100.0:
        # Scale to 0..100%; if higher raw value correlates positively with pump_on, higher raw = drier -> invert
        if corr_raw > 0:
            sm_pct = 100.0 * (sm_max - sm_vals) / max(1e-6, (sm_max - sm_min))
            scaling_note = f"ADC range [{sm_min:.1f}, {sm_max:.1f}] inverted (positive corr r={corr_raw:.3f} with motor ON indicates resistive/dry-high ADC)."
        else:
            sm_pct = 100.0 * (sm_vals - sm_min) / max(1e-6, (sm_max - sm_min))
            scaling_note = f"Scaled from [{sm_min:.1f}, {sm_max:.1f}] to [0, 100]%."
    else:
        sm_pct = sm_vals.clip(0.0, 100.0)
        scaling_note = "Values already in [0, 100]% range."

    # Sample up to 600 evenly spaced rows for fast evaluation
    step = max(1, len(sm_pct) // 600)
    urgencies = []
    pump_subset = []
    for i in range(0, len(sm_pct), step):
        et0, _ = compute_et0_penman_monteith(
            t_mean_c=float(t_vals.iloc[i]),
            rh_mean_pct=float(np.clip(h_vals.iloc[i], 5.0, 100.0)),
        )
        etc = round(1.0 * et0, 3)  # generic reference Kc=1.0 since crop is unreported
        res = fis.evaluate(float(sm_pct.iloc[i]), 0.0, etc)
        urgencies.append(res["urgency_score"])
        pump_subset.append(bool(pump_on.iloc[i]))

    urg_arr = np.array(urgencies)
    pump_arr = np.array(pump_subset)
    fis_pred_on = urg_arr >= 55.0
    agreement = float((fis_pred_on == pump_arr).mean())
    mean_urg_when_on = float(urg_arr[pump_arr].mean()) if pump_arr.any() else None
    mean_urg_when_off = float(urg_arr[~pump_arr].mean()) if (~pump_arr).any() else None

    return {
        "status": "evaluated",
        "file": target.name,
        "total_rows": int(len(df)),
        "valid_rows": int(len(sm_pct)),
        "evaluated_sample_size": int(len(urg_arr)),
        "pump_on_rate_pct": round(100.0 * float(pump_on.mean()), 2),
        "scaling_note": scaling_note,
        "mean_fis_urgency_when_motor_on": round(mean_urg_when_on, 2) if mean_urg_when_on is not None else None,
        "mean_fis_urgency_when_motor_off": round(mean_urg_when_off, 2) if mean_urg_when_off is not None else None,
        "threshold_55_agreement_pct": round(agreement * 100.0, 2),
    }


def main() -> None:
    fis = MamdaniIrrigationFIS()
    plot_membership_functions(fis)
    formal = verify_formal_properties(fis)
    sim_summary = run_nasa_fao56_baseline_simulation(fis)
    mendeley_summary = evaluate_mendeley_iot_reference(fis)

    # Illustrative test cases spanning diverse agronomic scenarios
    cases = [
        {"name": "Dry Soil + Heatwave (Mid-Season Rice)", "sm": 18.0, "rain": 0.0, "t": 36.0, "rh": 38.0, "crop": "rice", "stage": "mid_season", "method": "flood"},
        {"name": "Adequate Moisture + Monsoon Rain (Maize)", "sm": 76.0, "rain": 18.0, "t": 27.0, "rh": 82.0, "crop": "maize", "stage": "development", "method": "drip"},
        {"name": "Moderate Soil + No Rain (Cotton Mid)", "sm": 48.0, "rain": 1.0, "t": 33.0, "rh": 48.0, "crop": "cotton", "stage": "mid_season", "method": "drip"},
        {"name": "Low Moisture + Heavy Rain (Chickpea)", "sm": 26.0, "rain": 24.0, "t": 24.0, "rh": 75.0, "crop": "chickpea", "stage": "initial", "method": "sprinkler"},
        {"name": "Missing Soil Moisture Safety Check", "sm": None, "rain": 2.0, "t": 30.0, "rh": 55.0, "crop": "maize", "stage": "mid_season", "method": "drip"},
    ]
    case_outputs = []
    for c in cases:
        fao = evaluate_fao56_water_requirement(
            t_mean_c=c["t"],
            rh_mean_pct=c["rh"],
            rainfall_mm_day=c["rain"],
            crop_name=c["crop"],
            growth_stage=c["stage"],
            irrigation_method=c["method"],
            soil_type="loam",
        )
        f_out = fis.evaluate(c["sm"], fao.effective_rainfall_mm_day, fao.etc_mm_day)
        case_outputs.append({
            "scenario": c["name"],
            "inputs": c,
            "fao56": {
                "et0_mm_day": fao.et0_mm_day,
                "kc": fao.kc,
                "etc_mm_day": fao.etc_mm_day,
                "effective_rainfall_mm_day": fao.effective_rainfall_mm_day,
                "net_irrigation_req_mm_day": fao.net_irrigation_req_mm_day,
                "gross_irrigation_mm_day": fao.gross_irrigation_mm_day,
            },
            "fuzzy_output": {
                "status": f_out["status"],
                "urgency_score": f_out["urgency_score"],
                "urgency_category": f_out["urgency_category"],
                "top_rule": f_out["activated_rules"][0] if f_out["activated_rules"] else None,
            },
        })

    payload = {
        "fis_definition": fis.export_definition(),
        "formal_verification": formal,
        "nasa_fao56_simulation": sim_summary,
        "mendeley_iot_crosscheck": mendeley_summary,
        "test_cases": case_outputs,
    }
    (ART_DIR / "irrigation_experiment_results.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print("[OK] Saved irrigation verification results to", ART_DIR)
    print("Formal verification:", json.dumps(formal, indent=2))
    print("NASA FAO-56 Simulation:", json.dumps(sim_summary, indent=2))
    print("Mendeley IoT Cross-Check:", json.dumps(mendeley_summary, indent=2))


if __name__ == "__main__":
    main()
