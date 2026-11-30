# SIH26069 — Setup and Execution Guide

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Scope:** Local setup, inspection, testing, and web application launch for the `2021–2025` (`1,826`-day) retrospective weather regime discovery system  

---

## 1. System Requirements

| Requirement | Declared / Minimum Guidance | Observed Project Environment |
|---|---|---|
| **OS / Shell** | Windows 10/11 (PowerShell) or Linux | Windows x64, PowerShell |
| **Python** | Python `3.12` (`docs/workflow.md`) | `Python 3.12.4` inside `venv/` |
| **Node.js & npm** | `Node.js 18+`, `npm 11+` (`frontend/README.md`) | `Node v26.13.1`, `npm 11.20.0` |
| **Disk Storage** | `D:` drive recommended for ERA5 archives (`>50 GB` free checked by `check_storage.py` for downloads) | `~14.5 GB+` occupied on `D:\ERA5_Raw_Archive\` for existing `2021–2025` GRIBs, NetCDFs, `.npz`, and `.pkl`; `~55–73 MB` RAM at web API runtime |

---

## 2. Repository Structure (`<PROJECT_ROOT>`)

- `configs/` — `project_config.yaml`, `dataset_config.yaml`
- `weather_regimes/` — Canonical scientific package (`core/`, `ingestion/`, `preprocessing/`, `analysis/`, `features/`, `clustering/`)
- `src/` — Backward-compatibility CLI wrappers forwarding to `weather_regimes/`
- `backend/` — FastAPI app (`app/main.py`, `app/core/`, `app/routers/`, `app/schemas/`, `tests/`)
- `frontend/` — React + Vite SPA (`package.json`, `vite.config.js`, `src/`, `dist/`)
- `models/` — `pca_models_and_scores_2021_2025.pkl` (`53.7 MB`, excluded from Git) + legacy 2024 pilot `.pkl`
- `reports/` — Technical audits, PCA outputs (`reports/pca_2021_2025/`), and final SIH26069 documentation
- `tests/` — `9` scientific pytest/unittest modules (`48` tests, `26` subtests)
- `data/`, `outputs/` — Legacy 2024 pilot artifacts & EDA PNGs

## 3. External Archive Structure (`D:\ERA5_Raw_Archive\`)

Large binary datasets reside **outside** the Git repository on Drive `D:`:
- `D:\ERA5_Raw_Archive\era5_india_hourly_{2021..2025}.grib` (`~1.86–1.87 GB` each + `.idx`)
- `D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc` (`~146 MB` each)
- `D:\ERA5_Raw_Archive\processed\features\feature_matrix_{annual,monthly}_anom_2021_2025.npz` (`~575 MB`, `~581 MB`)
- `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\` (`assignments/`, `metrics/`, `models/`, `composites/`, `figures/`)

> **Important:** A clean Git clone on a new machine does **not** include `D:\ERA5_Raw_Archive\` or `models/*.pkl`. You do **not** need to re-download raw ERA5 GRIBs just to run the web application if the precomputed CSV, PCA pickle, composite `.npz`, and `.png` files are already present.

## 4. Configuration Files and Path Resolution

- `configs/project_config.yaml` sets `project.random_seed: 42` and canonical subdirectories.
- `configs/dataset_config.yaml` sets `era5.archive_root: "D:\\ERA5_Raw_Archive"`, `processed_root: "D:\\ERA5_Raw_Archive\\processed"`, domain bounds (`6–37°N, 68–98°E`, `0.25°`), `7` raw variables, `11` daily features, and `6` core PCA predictors.
- Both `weather_regimes/core/config.py` and `backend/app/core/config.py` resolve paths via `Path(__file__).resolve()`, making scripts and API startup working-directory independent.

## 5. Python Environment Setup

### Existing Project Workspace
A configured environment already exists at `<PROJECT_ROOT>\venv\`. Run Python directly via `.\venv\Scripts\python.exe` (or activate with `.\venv\Scripts\Activate.ps1`).

### Clean Machine Setup Note (Not Tested End-to-End Here)
> **Gap Notice:** `backend/requirements.txt` does **not** exist in the repository, and root `requirements.txt` lists unpinned scientific packages (`xarray`, `cfgrib`, `eccodes`, `netCDF4`, `pandas`, `numpy`, `scipy`, `matplotlib`, `seaborn`, `scikit-learn`, `jupyter`, `ipykernel`, `tqdm`) while omitting `pyyaml`, `psutil`, `cdsapi`, and the web/testing stack (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `anyio`, `pytest`).

To set up a fresh Python `3.12` virtual environment in PowerShell:
```powershell
python -m venv venv
.\venv\Scripts\python.exe -m pip install --upgrade pip
.\venv\Scripts\python.exe -m pip install -r requirements.txt
.\venv\Scripts\python.exe -m pip install pyyaml psutil cdsapi fastapi uvicorn pydantic httpx anyio pytest
```
*(Exact versions observed on the project host are recorded in `reports/SIH26069_reproducibility_checklist.md`.)*

## 6. Frontend Dependency Setup

Use the existing `frontend/package-lock.json` via `npm ci` (or `npm install` if modifying dependencies) inside `frontend/`:
```powershell
Set-Location "<PROJECT_ROOT>\frontend"
npm ci
```

## 7. Inspecting Existing Scientific Artifacts (Read-Only, Zero Recompute)

Run lightweight read-only inspection commands without triggering GRIB/NetCDF/PCA recomputation:
```powershell
Set-Location "<PROJECT_ROOT>"
.\venv\Scripts\python.exe -c "import pandas as pd, pickle; df=pd.read_csv(r'D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv'); print('Assignments:', df.shape, df['appA_K-Means_k4'].value_counts().sort_index().to_dict()); pca=pickle.load(open(r'models\pca_models_and_scores_2021_2025.pkl','rb')); print('PCA EOF1 A (%):', round(float(pca['pca_annual'].explained_variance_ratio_[0])*100, 2))"
```

## 8. Backend Startup Command & Expected URL

From `<PROJECT_ROOT>` (Terminal 1):
```powershell
Set-Location "<PROJECT_ROOT>"
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```
- **Backend Base URL:** `http://127.0.0.1:8000`
- **Swagger UI:** `http://127.0.0.1:8000/docs`
- **ReDoc UI:** `http://127.0.0.1:8000/redoc`

## 9. Frontend Startup Command & Expected URL

From `frontend/` (`package.json` scripts: `dev`, `build`, `lint`, `preview`) in Terminal 2:
```powershell
Set-Location "<PROJECT_ROOT>\frontend"
npm run dev
```
- **Frontend URL:** `http://localhost:5173`
- Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000` (configured in `frontend/vite.config.js`).
- To test the compiled production bundle instead: run `npm run build` followed by `npm run preview` (default preview port `4173`, or `-- --port 5173`, which also proxies `/api` to `http://127.0.0.1:8000` in Vite `8.4.0`; standalone cross-origin serving with `VITE_API_BASE_URL` requires matching `CORS_ORIGINS` in `backend/app/core/config.py`).

## 10. Checking API Health & Swagger Documentation

With the backend running:
```powershell
Invoke-RestMethod "http://127.0.0.1:8000/api/health" | ConvertTo-Json
```
Confirm `"status": "healthy"` and all 6 booleans in `data_artifacts` (`assignments_csv`, `metrics_csv`, `pca_model`, `primary_composites`, `clustering_figures`, `archive_accessible`) are `true`. Open `http://127.0.0.1:8000/docs` in a browser to explore endpoints interactively.

## 11. Running Backend and Scientific Tests

```powershell
Set-Location "<PROJECT_ROOT>"

# Backend API & consistency tests (65 tests)
.\venv\Scripts\python.exe -m pytest backend/tests -v --tb=short

# Scientific pipeline tests (48 tests, 26 subtests)
.\venv\Scripts\python.exe -m pytest tests -v --tb=short

# Combined suite
.\venv\Scripts\python.exe -m pytest backend/tests tests -v --tb=short

# Live server verification script (requires backend running on 127.0.0.1:8000)
.\venv\Scripts\python.exe backend/tests/verify_live.py
```

## 12. Building and Linting the Frontend

```powershell
Set-Location "<PROJECT_ROOT>\frontend"
npm run lint    # runs oxlint (0 errors, 25 non-blocking unused-var warnings observed)
npm run build   # builds production bundle into frontend/dist/
```

## 13. Stopping Local Development Servers

- Press `Ctrl + C` in the terminal running Uvicorn and `Ctrl + C` in the terminal running Vite.

## 14. Common Issues and Troubleshooting

| Symptom | Cause | Resolution |
|---|---|---|
| `PowerShell` fails with `&&` token error | Windows PowerShell 5.1 does not support `&&` | Use `;` or run commands on separate lines. |
| `pip.exe` exits silently with code `1` | Launcher wrapper path issue in venv | Invoke `.\venv\Scripts\python.exe -m pip ...` instead. |
| `/api/health` returns `"status": "degraded"` or `503` | `D:\ERA5_Raw_Archive` not mounted or `models\pca_models_and_scores_2021_2025.pkl` absent | Verify Drive `D:` is mounted and required files exist before restarting Uvicorn. |
| Frontend topbar shows `API unavailable` | Backend on `127.0.0.1:8000` is stopped or proxy unreachable | Start Uvicorn first and refresh browser. |
| Map legend labels temperatures as `K` | Open metadata defect (`VARIABLE_UNITS` / `VARIABLE_META` say `"K"` for `°C` data) | Expected current app behavior until approved fix; numeric values on map represent `°C`. |

## 15. Safe Guidance for CDS Credentials and External Data Access

- **Never** store CDS API keys or tokens inside repository files, `configs/`, `.env`, or Git commits.
- Only if fresh GRIB downloads are needed (`download_era5.py`), create `%USERPROFILE%\.cdsapirc` (Windows) or `~/.cdsapirc` (Linux/macOS) outside the repository containing `url: https://cds.climate.copernicus.eu/api` and your personal key, and verify permissions (`0600` on Unix).

## 16. Operations NOT to Rerun Casually

Do **not** casually execute these expensive/storage-heavy commands unless intentionally regenerating the full archive:
- `python -m weather_regimes.ingestion.download_era5 --execute` — multi-hour CDS API download (`~1.86 GB/year` network I/O).
- `python -m weather_regimes.preprocessing.preprocess_yearly --year <Y>` — reads `~1.86 GB` GRIB files and writes `~146 MB` NetCDFs per year.
- `python -m weather_regimes.features.feature_matrix --years 2021-2025 --overwrite` — overwrites `~1.16 GB` of compressed `float32` feature matrices (protected by `--overwrite`).
- `python -m weather_regimes.clustering.multi_year_clustering` (without `--skip-composites`) — runs `192` models (`~5.75 minutes` logged Phase 9 runtime), streams all `5` NetCDFs, and overwrites CSVs, models PKL, composite NPZs, and figures.
