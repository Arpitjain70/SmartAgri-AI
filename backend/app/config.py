"""Application configuration and paths for SmartAgri AI."""
from pathlib import Path
import os
import tempfile

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
APP_DATA_DIR = BACKEND_DIR / "app" / "data"
DATA_DIR = ROOT_DIR / "data"
ML_ARTIFACTS_DIR = BACKEND_DIR / "ml" / "artifacts"
IRRIGATION_ARTIFACTS_DIR = BACKEND_DIR / "irrigation" / "artifacts"

IS_VERCEL = bool(os.getenv("VERCEL") or os.getenv("VERCEL_ENV"))
_default_db = (Path(tempfile.gettempdir()) / "smartagri.db").as_posix() if IS_VERCEL else (BACKEND_DIR / "smartagri.db").as_posix()
DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{_default_db}")

CORS_ORIGINS = [
    o.strip()
    for o in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000").split(",")
    if o.strip()
]
NASA_POWER_BASE_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
