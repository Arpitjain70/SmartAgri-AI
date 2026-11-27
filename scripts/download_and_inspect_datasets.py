"""
Download and inspect real agricultural datasets for SmartAgri AI.
Sources:
1. Crop Recommendation Dataset (Atharva Ingle / Kaggle, Apache 2.0)
2. NASA POWER Agroclimatology Daily Data (NASA LaRC, Public Domain)
3. Mendeley Data Soil Moisture & Motor On/Off IoT Dataset (DOI: 10.17632/fpdwmm7nrb.1, CC BY NC 3.0)
"""
import json
from pathlib import Path
import httpx
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
PROC_DIR = ROOT / "data" / "processed"
RAW_DIR.mkdir(parents=True, exist_ok=True)
PROC_DIR.mkdir(parents=True, exist_ok=True)


def download_crop_recommendation() -> Path:
    dest = RAW_DIR / "Crop_recommendation.csv"
    if dest.exists() and dest.stat().st_size > 10000:
        print(f"[OK] Existing {dest}")
        return dest

    # Primary public raw mirrors of atharvaingle/crop-recommendation-dataset
    urls = [
        "https://raw.githubusercontent.com/gabbygab1233/Crop-Recommender/main/Crop_recommendation.csv",
        "https://raw.githubusercontent.com/Gladiator07/Harvestify/master/Data-processed/crop_recommendation.csv",
    ]
    for url in urls:
        try:
            print(f"Downloading Crop_recommendation.csv from {url} ...")
            with httpx.Client(timeout=30.0, follow_redirects=True) as client:
                r = client.get(url)
                if r.status_code == 200 and len(r.text) > 10000:
                    dest.write_bytes(r.content)
                    df = pd.read_csv(dest)
                    if set(["N", "P", "K", "temperature", "humidity", "ph", "rainfall", "label"]).issubset(df.columns):
                        print(f"[OK] Saved {dest} ({len(df)} rows, {len(df.columns)} cols)")
                        return dest
        except Exception as e:
            print(f"[WARN] Failed {url}: {e}")
    raise RuntimeError("Could not download Crop_recommendation.csv automatically.")


def download_nasa_power(name: str, lat: float, lon: float, start: str, end: str) -> Path:
    dest = RAW_DIR / f"nasa_power_{name}_{start}_{end}.csv"
    if dest.exists() and dest.stat().st_size > 1000:
        print(f"[OK] Existing {dest}")
        return dest

    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "T2M,T2M_MAX,T2M_MIN,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start,
        "end": end,
        "format": "JSON",
    }
    print(f"Fetching NASA POWER daily AG data for {name} ({lat}, {lon}) [{start}..{end}] ...")
    with httpx.Client(timeout=60.0, follow_redirects=True) as client:
        r = client.get(url, params=params)
        r.raise_for_status()
        payload = r.json()

    props = payload["properties"]["parameter"]
    dates = sorted(next(iter(props.values())).keys())
    rows = []
    for d in dates:
        row = {"date": d}
        for param, series in props.items():
            val = series.get(d, -999)
            row[param] = None if val == -999 or val == -999.0 else val
        rows.append(row)
    df = pd.DataFrame(rows)
    df.to_csv(dest, index=False)
    print(f"[OK] Saved {dest} ({len(df)} days)")
    return dest


def download_mendeley_iot() -> list[Path]:
    saved = []
    api_url = "https://data.mendeley.com/public-api/datasets/fpdwmm7nrb"
    print(f"Querying Mendeley Public API: {api_url} ...")
    try:
        with httpx.Client(timeout=30.0, follow_redirects=True) as client:
            r = client.get(api_url, headers={"Accept": "application/json"})
            if r.status_code != 200:
                print(f"[WARN] Mendeley API returned {r.status_code}")
                return saved
            payload = r.json()
            files = payload.get("files", []) if isinstance(payload, dict) else payload
            for f in files:
                fname = f.get("filename") or f.get("id") or "mendeley_file.csv"
                content_details = f.get("content_details") or {}
                dl_url = content_details.get("download_url") or f.get("download_url")
                if not dl_url:
                    continue
                dest = RAW_DIR / f"mendeley_{fname}"
                if not dest.exists():
                    print(f"Downloading {fname} ...")
                    fr = client.get(dl_url)
                    if fr.status_code == 200:
                        dest.write_bytes(fr.content)
                        print(f"[OK] Saved {dest} ({dest.stat().st_size} bytes)")
                if dest.exists():
                    saved.append(dest)
    except Exception as e:
        print(f"[WARN] Mendeley download error: {e}")
    return saved


def inspect_datasets(crop_path: Path, nasa_paths: list[Path], mendeley_paths: list[Path]) -> dict:
    report = {}

    crop_df = pd.read_csv(crop_path)
    report["crop_recommendation"] = {
        "file": str(crop_path.relative_to(ROOT)),
        "rows": int(len(crop_df)),
        "columns": list(crop_df.columns),
        "missing_values": {k: int(v) for k, v in crop_df.isna().sum().items()},
        "duplicate_rows": int(crop_df.duplicated().sum()),
        "num_classes": int(crop_df["label"].nunique()),
        "class_counts": {str(k): int(v) for k, v in crop_df["label"].value_counts().items()},
        "feature_summary": crop_df.drop(columns=["label"]).describe().round(4).to_dict(),
    }

    report["nasa_power"] = []
    for np_path in nasa_paths:
        ndf = pd.read_csv(np_path)
        report["nasa_power"].append({
            "file": str(np_path.relative_to(ROOT)),
            "rows": int(len(ndf)),
            "columns": list(ndf.columns),
            "missing_values": {k: int(v) for k, v in ndf.isna().sum().items()},
            "date_range": [str(ndf["date"].min()), str(ndf["date"].max())],
            "summary": ndf.drop(columns=["date"]).describe().round(4).to_dict(),
        })

    report["mendeley_iot"] = []
    for mp in mendeley_paths:
        if mp.suffix.lower() == ".csv":
            mdf = pd.read_csv(mp)
        elif mp.suffix.lower() in (".xlsx", ".xls"):
            mdf = pd.read_excel(mp)
        else:
            continue
        report["mendeley_iot"].append({
            "file": str(mp.relative_to(ROOT)),
            "rows": int(len(mdf)),
            "columns": list(mdf.columns),
            "missing_values": {str(k): int(v) for k, v in mdf.isna().sum().items()},
            "duplicate_rows": int(mdf.duplicated().sum()),
            "sample_head": mdf.head(3).to_dict(orient="records"),
        })

    out_json = PROC_DIR / "dataset_inspection.json"
    out_json.write_text(json.dumps(report, indent=2, default=str), encoding="utf-8")
    print(f"[OK] Wrote inspection report to {out_json}")
    return report


if __name__ == "__main__":
    crop_path = download_crop_recommendation()
    nasa_gn = download_nasa_power("greater_noida", 28.4744, 77.5040, "20240101", "20241231")
    nasa_pune = download_nasa_power("pune", 18.5204, 73.8567, "20240101", "20241231")
    mendeley_files = download_mendeley_iot()
    inspect_datasets(crop_path, [nasa_gn, nasa_pune], mendeley_files)
