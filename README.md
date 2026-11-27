# SmartAgri AI — Intelligent Crop Recommendation and Precision Irrigation

An explainable, provenance-aware smart-agriculture research project and full-stack web platform combining **Supervised Machine Learning (Random Forest + SHAP + OOD detection)** for crop recommendation with **FAO-56 Penman-Monteith Evapotranspiration** and a **27-rule Mamdani Fuzzy Inference System** for precision irrigation decision support.

---

## Key Features
- **Modular Two-Branch Architecture:** Strictly separates pre-planting crop classification from in-season irrigation scheduling while tagging every metric with its exact data provenance (`User Input`, `NASA POWER API`, `ML Model`, `FAO-56 Physics`, `Mamdani FIS`).
- **Explainable Crop Classifier:** Benchmarked across 6 models (Decision Tree, KNN, SVM-RBF, Random Forest, Gradient Boosting, XGBoost) under leakage-controlled 5-fold stratified CV and a held-out 20% test set (`99.32%` test accuracy/Macro-F1). Includes local **SHAP** attributions and **Mahalanobis OOD** warnings.
- **Physics-Grounded Fuzzy Irrigation:** Computes daily FAO-56 $ET_0$ and stage-specific $ET_c = K_c \times ET_0$ for all 22 crops, adjusts for USDA-SCS effective rainfall, and evaluates a verified 27-rule Mamdani FIS—strictly distinguishing *Urgency Score (0–100)*, *Net Requirement (mm/day)*, and *Efficiency-Adjusted Gross Application*.
- **Full-Stack Web Platform & PDF Reports:** React + TypeScript + Tailwind + Recharts frontend backed by FastAPI, SQLite audit logging, live NASA POWER fallback, and ReportLab A4 PDF export.
- **Complete Research Package:** Reproducible training/verification scripts, editable IEEEtran LaTeX paper (`paper/main.tex`), 14-slide PowerPoint presentation (`presentation/SmartAgri_AI_Presentation.pptx`), and Viva Q&A (`docs/viva_qa.md`).

---

## Folder Structure
```text
arpit project/
├── backend/
│   ├── app/                  # FastAPI application, SQLite models, Pydantic schemas, services
│   ├── ml/                   # ML training pipeline, SHAP, OOD stats & saved models
│   ├── irrigation/           # Formal fuzzy verification, NASA POWER simulation & Mendeley check
│   ├── tests/                # Pytest unit & integration tests
│   └── requirements.txt
├── frontend/                 # React + TypeScript + Tailwind CSS + Recharts web app
├── data/
│   ├── raw/                  # Downloaded Kaggle, NASA POWER & Mendeley datasets
│   ├── processed/            # JSON inspection reports
│   └── data_dictionary.md
├── docs/                     # Phase 1–3 research reports, architecture & Viva Q&A
├── paper/                    # IEEE LaTeX manuscript (main.tex, references.bib, figures/)
├── presentation/             # 14-slide PowerPoint deck (SmartAgri_AI_Presentation.pptx)
├── scripts/                  # Dataset download & diagram/presentation generators
└── .env.example
```

---

## Local Setup Instructions (Windows / PowerShell / VS Code)

### 1. Create Python Virtual Environment & Install Backend Dependencies
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
```
*(If `python` points to an inactive Windows Store alias, use your direct Python executable, e.g. `C:\Users\<user>\AppData\Local\Python\bin\python.exe -m venv .venv`.)*

### 2. Download & Inspect Real Datasets
```powershell
.\.venv\Scripts\python.exe scripts\download_and_inspect_datasets.py
```

### 3. Train ML Models & Run Fuzzy/FAO-56 Experiments
```powershell
.\.venv\Scripts\python.exe backend\ml\train_pipeline.py
.\.venv\Scripts\python.exe backend\irrigation\verify_fuzzy.py
```

### 4. Run Automated Tests
```powershell
.\.venv\Scripts\python.exe -m pytest backend\tests -v
```

### 5. Start the FastAPI Backend
```powershell
cd backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --port 8000
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### 6. Install & Start the React Frontend (new terminal)
```powershell
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser to test:
1. **Field Assessment** → select a preset or enter soil/weather/crop details (or click *Auto-Fill Weather from NASA POWER*) and submit.
2. **Crop & Irrigation Results** → inspect SHAP drivers, OOD status, FAO-56 water balance, activated fuzzy rules, and click **Download Personalized PDF Report**.
3. **Research & Models** → inspect executed CV/test metrics, confusion matrix, membership functions, and NASA/Mendeley evaluation results.

## Deploying to Vercel (Full-Stack: React + FastAPI Serverless)
This repository is pre-configured for **one-click full-stack Vercel deployment** via [vercel.json](vercel.json), [api/index.py](api/index.py), and root [requirements.txt](requirements.txt):

1. Push this project folder to a GitHub/GitLab/Bitbucket repository (ensure `backend/ml/artifacts/rf_portable.npz`, `*.json`, and `frontend/public/artifacts/` are committed).
2. Import the repository in **Vercel** (`https://vercel.com/new`) with the **Framework Preset: Other** (automatically reads `vercel.json`) and root directory `.`.
3. Click **Deploy**:
   - Vercel builds `frontend/` (`cd frontend && npm install && npm run build`) into `frontend/dist` and serves all UI + static research plots from the CDN.
   - Vercel deploys `api/index.py` using lightweight runtime dependencies (`fastapi`, `pydantic`, `numpy`, `httpx`, `reportlab`, `sqlalchemy` — excluding heavy training-only libraries like `scipy`, `pandas`, `xgboost`, `matplotlib`, and `scikit-learn` via `rf_portable.npz` and pure-NumPy TreeSHAP/Mamdani inference).
   - Optionally set `DATABASE_URL` in Vercel Environment Variables (e.g., Neon/Supabase PostgreSQL) for persistent assessment history; if unset, Vercel automatically uses `/tmp/smartagri.db`.
4. Alternatively, deploy from CLI:
   ```powershell
   npm i -g vercel
   vercel --prod
   ```

---

## Disclaimer
SmartAgri AI is an academic advisory decision-support prototype. ML probabilities represent statistical pattern matches to the training dataset—not yield or profit guarantees—and the irrigation module does not automate physical water pumps.
