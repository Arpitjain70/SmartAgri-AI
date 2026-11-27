# System Architecture & API Documentation

## 1. System Architecture Diagram
```
+-------------------------------------------------------------------+
|               React + TypeScript + Tailwind + Recharts            |
|  [Home]  [Field Input]  [Crop & Irrigation Results]  [Research]   |
+---------------------------------+---------------------------------+
                                  | REST / JSON + PDF Blob
+---------------------------------v---------------------------------+
|                        FastAPI Backend (Python)                   |
|  +-----------------------+    +--------------------------------+  |
|  | Input Validation      |    | NASA POWER Weather Service     |  |
|  | (Pydantic Schemas)    |--->| (Live API + Local CSV Fallback)|  |
|  +-----------+-----------+    +----------------+---------------+  |
|              |                                 |                  |
|      +-------v--------+                +-------v--------+         |
|      | Crop ML Module |                | Irrigation Mod |         |
|      | Random Forest  |                | FAO-56 PM ET0  |         |
|      | + SHAP + OOD   |                | + Kc + Mamdani |         |
|      +-------+--------+                +-------+--------+         |
|              |                                 |                  |
|              +----------------+----------------+                  |
|                               v                                   |
|            SQLite Audit DB + ReportLab PDF Generator              |
+-------------------------------------------------------------------+
```

## 2. Database Schema (`assessments` table in SQLite / PostgreSQL)
- `id` (INTEGER PK)
- `created_at` (DATETIME UTC)
- `country`, `state`, `district`, `village_or_city` (VARCHAR)
- `latitude`, `longitude` (FLOAT)
- `selected_crop`, `recommended_crop` (VARCHAR)
- `irrigation_urgency`, `net_irrigation_mm_day` (FLOAT)
- `request_payload`, `response_payload` (JSON)

## 3. REST API Endpoints
- `GET /api/health` — Service health probe.
- `GET /api/metadata` — Supported 22 crops, 4 growth stages, irrigation efficiencies, soil TAW values.
- `GET /api/weather/nasa-power?latitude=...&longitude=...` — Fetches live NASA POWER AG weather with cached fallback.
- `POST /api/crop/recommend` — Standalone ML crop prediction + SHAP + Mahalanobis OOD check.
- `POST /api/irrigation/assess` — Standalone FAO-56 ET0/ETc + Mamdani FIS urgency assessment.
- `POST /api/assess` — Unified modular assessment with provenance tracking & SQLite persistence.
- `POST /api/report/pdf` — Generates downloadable A4 PDF advisory report.
- `GET /api/research/summary` — Returns executed ML & irrigation experiment metrics and static plot URLs.
- `GET /api/assessments/recent` — Lists recent logged assessments.

## 4. Security, Error Handling & Deployment Notes
- Input validation strictly enforced via Pydantic bounds (e.g., soil moisture `[0,100]`, pH `[2.5,10.5]`, lat/lon bounds).
- Missing-input fail-safes prevent fabricated irrigation depths or silent NaN propagation.
- **Deployment:** Frontend deploys cleanly to **Vercel** (`npm run build`); Backend deploys to **Render/Railway** (`uvicorn app.main:app --host 0.0.0.0 --port $PORT` inside `backend/`). Note free-tier cold starts (~30s on Render) and ephemeral SQLite storage (recommend managed PostgreSQL via `DATABASE_URL` in production).
