"""
Weather integration service using NASA POWER Agroclimatology API
with graceful local fallback from verified downloaded climatology records.
Uses Python stdlib csv (zero pandas dependency) for lightweight serverless deployment.
"""
from __future__ import annotations
import csv
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List
import httpx
from app.config import APP_DATA_DIR, DATA_DIR, NASA_POWER_BASE_URL


def _read_fallback_csv() -> List[Dict[str, Any]]:
    candidates = [
        APP_DATA_DIR / "nasa_power_greater_noida_2024.csv",
        DATA_DIR / "raw" / "nasa_power_greater_noida_20240101_20241231.csv",
    ]
    csv_path = next((p for p in candidates if p.exists()), None)
    if csv_path is None:
        return []
    rows: List[Dict[str, Any]] = []
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for raw in reader:
            try:
                rows.append({
                    "date": str(raw["date"]),
                    "T2M": float(raw["T2M"]),
                    "T2M_MAX": float(raw["T2M_MAX"]),
                    "T2M_MIN": float(raw["T2M_MIN"]),
                    "RH2M": float(raw["RH2M"]),
                    "WS2M": float(raw["WS2M"]),
                    "ALLSKY_SFC_SW_DWN": float(raw["ALLSKY_SFC_SW_DWN"]),
                    "PRECTOTCORR": float(raw["PRECTOTCORR"]),
                })
            except (KeyError, ValueError, TypeError):
                continue
    return rows


def fetch_nasa_power_recent(latitude: float, longitude: float) -> Dict[str, Any]:
    """
    Fetch recent 7-day NASA POWER daily agroclimatology data for (latitude, longitude).
    NASA POWER typically lags by ~2-5 days, so we query a 12-day window ending 3 days ago
    and return the latest valid record plus 7-day averages.
    Falls back cleanly to cached local NASA POWER station data if offline/unreachable.
    """
    end_dt = datetime.now(timezone.utc) - timedelta(days=3)
    start_dt = end_dt - timedelta(days=12)
    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR",
        "community": "AG",
        "longitude": round(longitude, 4),
        "latitude": round(latitude, 4),
        "start": start_dt.strftime("%Y%m%d"),
        "end": end_dt.strftime("%Y%m%d"),
        "format": "JSON",
    }
    try:
        with httpx.Client(timeout=8.0, follow_redirects=True) as client:
            resp = client.get(NASA_POWER_BASE_URL, params=params)
            resp.raise_for_status()
            payload = resp.json()
        props = payload["properties"]["parameter"]
        dates = sorted(next(iter(props.values())).keys())
        valid_rows = []
        for d in dates:
            row: Dict[str, Any] = {"date": d}
            ok = True
            for p_name, series in props.items():
                v = series.get(d, -999)
                if v is None or v <= -990:
                    ok = False
                    break
                row[p_name] = float(v)
            if ok:
                valid_rows.append(row)
        if valid_rows:
            latest = valid_rows[-1]
            last7 = valid_rows[-7:]
            return {
                "source": "NASA POWER Live API (Agroclimatology)",
                "status": "live",
                "latitude": latitude,
                "longitude": longitude,
                "observation_date": latest["date"],
                "temperature_c": round(latest["T2M"], 2),
                "t_max_c": round(latest["T2M_MAX"], 2),
                "t_min_c": round(latest["T2M_MIN"], 2),
                "humidity_pct": round(latest["RH2M"], 2),
                "wind_speed_ms": round(latest["WS2M"], 2),
                "solar_rad_mj_m2_day": round(latest["ALLSKY_SFC_SW_DWN"], 2),
                "daily_rainfall_mm": round(latest["PRECTOTCORR"], 2),
                "recent_7d_rainfall_mm": round(sum(r["PRECTOTCORR"] for r in last7), 2),
                "history_7d": last7,
            }
    except Exception as exc:
        err_msg = str(exc)
    else:
        err_msg = "No non-sentinel recent days returned by NASA POWER"

    rows = _read_fallback_csv()
    if rows:
        tail7 = rows[-7:]
        latest = tail7[-1]
        return {
            "source": f"Cached NASA POWER Greater Noida Climatology Fallback ({err_msg})",
            "status": "fallback",
            "latitude": latitude,
            "longitude": longitude,
            "observation_date": latest["date"],
            "temperature_c": round(latest["T2M"], 2),
            "t_max_c": round(latest["T2M_MAX"], 2),
            "t_min_c": round(latest["T2M_MIN"], 2),
            "humidity_pct": round(latest["RH2M"], 2),
            "wind_speed_ms": round(latest["WS2M"], 2),
            "solar_rad_mj_m2_day": round(latest["ALLSKY_SFC_SW_DWN"], 2),
            "daily_rainfall_mm": round(latest["PRECTOTCORR"], 2),
            "recent_7d_rainfall_mm": round(sum(r["PRECTOTCORR"] for r in tail7), 2),
            "history_7d": tail7,
        }

    return {
        "source": f"Unavailable ({err_msg})",
        "status": "unavailable",
        "latitude": latitude,
        "longitude": longitude,
    }
