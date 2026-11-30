# SIH26069 — System Architecture

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Application Scope:** Retrospective five-year (`2021–2025`, `1,826`-day) ERA5 reanalysis discovery & research platform (not an operational forecasting system)  

---

## 1. System Purpose and Scope

The SIH26069 platform is a decoupled offline scientific research pipeline coupled with a read-only analytical web interface. It enables researchers to:
1. Process multi-gigabyte hourly ECMWF ERA5 reanalysis archives into validated daily multivariate fields over a rectangular South Asian domain (`6.00°N–37.00°N`, `68.00°E–98.00°E`, `0.25°`, `125 × 121 = 15,125` cells, not an exact India land mask).
2. Execute unsupervised EOF/PCA dimensionality reduction (`75` retained components) and `192`-configuration clustering experiments (`2021–2025`, `1,826` days).
3. Inspect the primary audited four-regime model (**Approach A · K-Means · K=4 · 12 PCs**), spatial physical composites, daily regime sequences, transition probabilities, and model comparison metrics through a FastAPI backend and six-page React + Vite single-page application (SPA).

---

## 2. High-Level Architecture and Component Boundaries

The system separates **heavy batch scientific computation** (`weather_regimes/` + `D:\ERA5_Raw_Archive\`) from **lightweight runtime serving** (`backend/` + `frontend/`):

```mermaid
flowchart LR
    subgraph External["External Storage & Sources"]
        CDS["Copernicus CDS API"]
        D_RAW["D:\\ERA5_Raw_Archive\\*.grib\n(2021-2025 hourly GRIB, ~1.86 GB/yr)"]
        D_PROC["D:\\ERA5_Raw_Archive\\processed\\\nera5_india_daily_2021..2025.nc (~146 MB/yr)\nfeatures/*.npz (~575-581 MB)\nclustering_2021_2025/ (CSV, PKL, NPZ, PNG)"]
    end

    subgraph RepoSci["Repository Scientific Layer (<PROJECT_ROOT>)"]
        CFG["configs/\nproject_config.yaml\ndataset_config.yaml"]
        PKG["weather_regimes/\ningestion · preprocessing · features · clustering\n(+ src/ CLI wrappers)"]
        C_PCA["models/pca_models_and_scores_2021_2025.pkl\nreports/pca_2021_2025/\noutputs/eda/"]
        PILOT["Legacy 2024 Pilot Artifacts\ndata/processed/*2024*\nmodels/pca_models_and_scores.pkl\noutputs/regime_discovery/"]
    end

    subgraph App["Web Serving Layer (Local Dev / Preview)"]
        BE["FastAPI Backend (backend/app/main.py)\nUvicorn 127.0.0.1:8000\nDataCache singleton"]
        FE["React 19 + Vite 8 SPA (frontend/)\nlocalhost:5173 (/api proxy -> :8000)\n6 Analysis Pages"]
        USER["Researcher Browser"]
    end

    CDS -->|download_era5.py| D_RAW
    D_RAW -->|preprocess_yearly.py| D_PROC
    CFG --> PKG
    D_PROC <-->|feature_matrix.py, eof_pca.py,\nmulti_year_clustering.py| PKG
    PKG -->|writes PCA archive & figures| C_PCA
    D_PROC -->|startup CSV + lazy composite NPZ + PNGs| BE
    C_PCA -->|startup PCA PKL + PNGs| BE
    BE <-->|REST JSON + PNG via /api| FE
    FE <--> USER
```

---

## 3. Scientific Processing Layer

Implemented cleanly as an offline Python package (`weather_regimes/`, mirrored by 17 thin CLI wrappers in `src/`):

| Package / Directory | Core Modules | Architectural Responsibility |
|---|---|---|
| `weather_regimes/core/` | `config.py` | Working-directory-independent `Path` resolution reading `configs/project_config.yaml` and `configs/dataset_config.yaml`; `resolve_processed_nc()` prioritizes `D:\ERA5_Raw_Archive\processed\` before local `C:` fallback; zero import-time side effects. |
| `weather_regimes/ingestion/` | `download_era5.py`, `check_storage.py`, `inspect_data.py`, `verify_grib.py` | Disk readiness audit, CDS batch acquisition (`reanalysis-era5-single-levels`), SHA-256 manifest logging, GRIB message group inspection, and `valid_time` completeness diagnostics. |
| `weather_regimes/preprocessing/` | `preprocess_yearly.py`, `validate_yearly.py`, `preprocess_2024.py`, `audit_pipeline.py`, `quality_check.py` | Aggregates 24 hourly GRIB steps into 11 daily variables (`-273.15` °C conversion, August–Roche–Magnus RH, `tp × 1000` mm/day), runs 8-point physical/coordinate/GRIB cross-checks, writes yearly NetCDFs to `D:`. |
| `weather_regimes/features/` | `feature_matrix.py` | Evaluates temperature collinearity (`r > 0.992`), applies `np.log1p` to precipitation, builds Approach A & B anomalies, divides by scalar domain-wide $\sigma_v$, applies $\sqrt{\text{clip}(\cos(\phi), 0, 1)}$ once, and writes `(1826, 90750)` `float32` `.npz` matrices. |
| `weather_regimes/clustering/` | `eof_pca.py`, `multi_year_clustering.py`, `cluster_models.py`, `season_baseline.py`, `interpret_regimes.py`, `audit_regimes.py` | Fits `75`-component Randomized SVD (`random_state=42`), executes `192` clustering runs (`K-Means`, `GMM_diag`, `GMM_full`, `Agglomerative_Ward`, $K=3\dots8$), computes Markov transitions, renders figures, and aggregates 10-variable spatial composites from daily NetCDFs. |
| `weather_regimes/analysis/` | `eda.py` | Pilot exploratory spatial composites and correlation figures saved to `outputs/eda/`. |

---

## 4. Storage Partitioning: External Archive vs. Repository vs. Legacy Pilot

Raw ERA5 files are **not** stored inside the Git repository; `.gitignore` excludes `*.grib`, `*.nc`, `*.npz`, `*.idx`, and `models/*.pkl`.

| Storage Tier | Filesystem Root | Contents & Lifecycle Status |
|---|---|---|
| **External Raw & Multi-Year Archive (Authoritative)** | `D:\ERA5_Raw_Archive\` | **Raw GRIBs (2021–2025):** `era5_india_hourly_{2021..2025}.grib` (`~1.86–1.87 GB` each + `.idx`).<br>**Daily NetCDFs (2021–2025):** `processed/era5_india_daily_{2021..2025}.nc` (`~146 MB` each).<br>**5-Year Feature Matrices:** `processed/features/feature_matrix_{annual,monthly}_anom_2021_2025.npz` (`~575 MB` / `~581 MB`).<br>**5-Year Clustering Archive:** `processed/clustering_2021_2025/` (`assignments/`, `metrics/`, `models/`, `composites/`, `figures/`). |
| **Repository Source, App & 5-Year PCA Cache** | `<PROJECT_ROOT>/` | `weather_regimes/`, `src/`, `configs/`, `backend/`, `frontend/`, `tests/`, `reports/`, plus `models/pca_models_and_scores_2021_2025.pkl` (`53.7 MB`) and `reports/pca_2021_2025/`. |
| **Legacy 2024 Pilot Artifacts (Historical Only)** | `<PROJECT_ROOT>/` | `data/processed/era5_india_daily_2024.nc`, `data/processed/feature_matrix_{annual,monthly}_anom.npz`, `models/pca_models_and_scores.pkl`, `outputs/regime_discovery/` — preserved intact for regression checks, not served as primary 5-year results. |

---

## 5. Backend Architecture (`backend/`)

FastAPI `0.165.0` REST application running under Uvicorn (`0.55.0`), anchored via `Path(__file__).resolve()` in `backend/app/core/config.py`:

- **`backend/app/main.py`:** Defines `lifespan` startup/shutdown context, registers CORS middleware (`GET`-only across local dev origins), mounts seven domain routers under `/api`, exposes three pre-rendered `.png` figure endpoints (`/api/figures/{clustering,pca,eda}/{filename}`), and serves `/` plus OpenAPI docs (`/docs`, `/redoc`, `/openapi.json`).
- **`backend/app/core/config.py`:** Centralizes `D:` and `C:` artifact paths, `PRIMARY_*` model constants (`Approach_A`, `K-Means`, `K=4`, `12` PCs, `appA_K-Means_k4`), domain bounds, IMD season definitions, and `VARIABLE_UNITS`. *(Open defect: `VARIABLE_UNITS` currently specifies `"K"` for temperatures despite `°C` values.)*
- **`backend/app/core/data_loader.py`:** Thread-safe `DataCache` singleton holding startup DataFrames/PCA arrays and lazy composite dictionary.
- **`backend/app/schemas/responses.py`:** `15` Pydantic `BaseModel` schemas enforcing strict JSON typing.
- **`backend/app/routers/`:** Seven modular routers (`health.py`, `dataset.py`, `regimes.py`, `daily.py`, `transitions.py`, `composites.py`, `models.py`).

---

## 6. Frontend Architecture (`frontend/`)

React `19.3.1` + Vite `8.4.0` single-page application:

- **Routing (`frontend/src/App.jsx`):** `BrowserRouter` with index redirect `/` → `/dashboard` and six routes wrapped inside `AppLayout.jsx`:
  1. `Dashboard` (`/dashboard`, `pages/Dashboard.jsx`) — overview KPI strip, regime frequency table, Recharts Donut/Pie & yearly stacked bar charts, primary model metrics, 6-step pipeline summary.
  2. `Interactive Weather Map` (`/map`, `pages/MapPage.jsx`) — HTML5 `<canvas>` (`121×125`) composite raster across 4 regimes, 10 variables, `Absolute`/`Anomaly` toggle, color legend, and published figure.
  3. `Daily Regime Explorer` (`/explorer`, `pages/Explorer.jsx`) — date input (`2021-01-01`..`2025-12-31`), `Previous`/`Next` day stepping, primary assignment badge, and 36-experiment table.
  4. `Regime Analytics` (`/analytics`, `pages/Analytics.jsx`) — population table, 100%-stacked IMD seasonal bar chart, annual counts chart + table (`2021–2025`), physical descriptions, and published robustness PNG.
  5. `Transition Analysis` (`/transitions`, `pages/Transitions.jsx`) — `1,825` transitions card, regime persistence cards, `4×4` row-normalized probability matrix, raw counts table, and transition PNG.
  6. `Model Performance` (`/performance`, `pages/Performance.jsx`) — primary metrics strip, Approach A & B PCA scree/cumulative Recharts line plots, `K=3` vs. `K=4` rationale table, Approach B exploratory qualification, diagnostic PNGs, and top 12 Approach A experiments sorted by ARI.
- **State, Client & Styling:**
  - `@tanstack/react-query` (`staleTime: 5 min`, `retry: 2`, `refetchOnWindowFocus: false` in `main.jsx`) manages caching and request deduplication.
  - `frontend/src/services/api.js` wraps native `fetch()` against `VITE_API_BASE_URL` (if defined) or `'/api'`.
  - `frontend/src/utils/regimes.js` holds canonical regime colors (`#0d9488`, `#0891b2`, `#6366f1`, `#d97706`), physical descriptions, `VARIABLE_META`, and numeric formatters. *(Open defect: `VARIABLE_META` lists `'K'` for temperature units.)*
  - `frontend/src/components/` provides `RegimeBadge.jsx` and `LoadingState.jsx` (`LoadingState`, `ErrorState`, `EmptyState`).
  - `frontend/src/styles/design-system.css` implements custom responsive CSS (collapsing sidebar `220px` → `56px` at `<=1024px`, `overflow-x: auto` table panels).

---

## 7. Backend/Frontend Communication & Configuration

- **Development & Preview Proxy (`frontend/vite.config.js`):** Vite listens on port `5173` and forwards `/api/*` requests directly to `http://127.0.0.1:8000`, avoiding cross-origin issues during `npm run dev` and `npm run preview`.
- **Direct Deployment Override (`frontend/.env.example`):** `VITE_API_BASE_URL=http://127.0.0.1:8000` is read by `services/api.js` at build/dev time (`${ENV_BASE}/api`), requiring the serving origin to match `CORS_ORIGINS` in `backend/app/core/config.py`.

---

## 8. Data Caching and Composite Loading Strategy

| Artifact | Load Timing | Memory / Strategy |
|---|---|---|
| `cluster_assignments_2021_2025.csv` (`1,826 × 40`) | **Startup** (`lifespan`) | Loaded into `DataCache.assignments_df` (`~0.3 MB`). |
| `multi_year_clustering_metrics_summary.csv` (`192 × 25`) | **Startup** (`lifespan`) | Loaded into `DataCache.metrics_df` (`~0.2 MB`). |
| `pca_models_and_scores_2021_2025.pkl` (`53.7 MB` on disk) | **Startup** (`lifespan`) | Loaded into `DataCache.pca_data` (`~54 MB`; `~1 s` init). |
| `physical_composites_*.npz` (up to `4` files, `~4.5–5.7 MB` each) | **Lazy on first request** | Thread-locked `_composites_lock` dict caches loaded `.npz` arrays per `model_id` (`~4.4 MB` RAM each). |
| Daily NetCDFs (`697 MB`), Feature Matrices (`1.16 GB`), Clustering Models PKL (`8.1 MB`) | **Never loaded at startup** | `DataCache.get_daily_snapshot()` opens one yearly NetCDF on demand via `xarray` (no router currently exposes it). |

---

## 9. Error Handling and Validation Boundaries

- **Startup Degraded Mode (`main.py:50–52`):** If required artifacts (`assignments_csv`, `metrics_csv`, `pca_model`) are missing at boot, FastAPI catches `FileNotFoundError`, logs a `DEGRADED` warning, keeps `/api/health` returning `"status": "degraded"`, and lets data endpoints return `HTTP 503`.
- **Request Validation:** Invalid date format returns `422` (FastAPI `date` parsing); out-of-range dates (`< 2021-01-01` or `> 2025-12-31`) return `400`; invalid `regime_id` (`< 0` or `>= 4`) returns `400`; missing composite model returns `404`; figure endpoints reject `..`, `/`, `\`, and non-`.png` filenames with `400` and missing PNGs with `404`.
- **Array Sanitization:** `_sanitize_array()` replaces any `NaN`/`Inf` with `0.0` (and scalar `None`) and rounds arrays to 4 decimal places for valid JSON serialization.
- **Frontend States:** React Query failures render `ErrorState` cleanly rather than blank screens; missing static figures collapse cleanly via `onError`.

---

## 10. Runtime and Local Development Topology

- **Local two-process runtime on Windows:** Python `3.12.4` virtual environment (`venv\`) executes `uvicorn backend.app.main:app --host 127.0.0.1 --port 8000`; Node (`v26.13.1` / `npm 11.20.0` tested) executes Vite (`npm run dev` or `npm run build && npm run preview`) inside `frontend/`.

---

## 11. Security Assumptions and Deployment Limitations

- **Localhost Research Scope:** No user authentication, authorization, TLS termination, or rate limiting is implemented; CORS allows only localhost/127.0.0.1 dev ports (`5173`, `3000`). HTTP methods in CORS are restricted to `GET`.
- **Filesystem Safety:** Request parameters never construct raw filesystem paths directly; composite model names resolve only to `D:\...\composites\physical_composites_{model}.npz`, and figure names are sanitized against path traversal.
- **Standalone Static Deployment Caveat:** Serving `frontend/dist/` from a separate host/port with `VITE_API_BASE_URL` requires expanding `CORS_ORIGINS` in `backend/app/core/config.py`.

---

## 12. Architecture Decisions and Trade-Offs

| Decision | Trade-Off / Rationale |
|---|---|
| **Precomputed Artifact Serving vs. Live ML Execution** | Serving precomputed CSV/NPZ/PKL results keeps startup `< 2 s` and memory `< 75 MB`, avoiding reloading `1.16 GB` feature matrices on API requests, at the cost of serving fixed `2021–2025` models rather than ad-hoc re-clustering. |
| **External Drive `D:` Isolation** | Preserves `C:` disk space and keeps Git clean (`14.5 GB+` raw/processed artifacts remain on `D:`), assuming `D:` is mounted at runtime. |
| **HTML5 `<canvas>` Raster Grid vs. Leaflet Tile Map** | Renders native `125 × 121` regular grid cells directly from composite JSON with zero external basemap dependencies or tile-projection distortion, at the trade-off of omitting coastline/border vector overlays and pixel hover tooltips in Phase 10C. |
| **JSON Composite Grid Payload (`~7 MB` for all 10 variables)** | Sending all 10 variables per regime in one `/api/regimes/{id}/composites` response lets users switch variables instantaneously client-side without extra HTTP calls, at the cost of a heavier initial regime composite payload. |
