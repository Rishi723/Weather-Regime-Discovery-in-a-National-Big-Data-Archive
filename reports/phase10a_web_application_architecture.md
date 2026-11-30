# Phase 10A — Web Application Architecture Report
## Weather Regime Discovery in a National Big Data Archive (SIH26069)

**Date**: 29 November 2026  
**Phase**: 10A — Inspection & Design (no code implementation)  
**Status**: ✅ COMPLETE

---

## 1. Executive Summary

This document specifies the full-stack web application architecture for the SIH26069
Weather Regime Discovery demonstration. The application will provide an interactive
browser-based interface to the five-year (2021–2025) ERA5 weather regime analysis
covering India (6°N–37°N, 68°E–98°E).

**Technology stack**:
- **Backend**: Python FastAPI + Uvicorn
- **Frontend**: React 19 + Vite + Leaflet.js / Plotly.js
- **Data layer**: Read-only access to existing scientific artifacts (CSV, NPZ, PKL, PNG)

> [!IMPORTANT]
> FastAPI, Uvicorn, and Pydantic are **NOT** currently installed in the project venv.
> They must be added before Phase 10B implementation.
> Node.js v26.13.1 and npm 11.20.0 **ARE** available system-wide.

---

## 2. Existing Project Structure

### 2.1 Project Root

```
C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery\
```

### 2.2 Complete File Map

```
Weather_Regime_Discovery/
├── .gitignore
├── README.md
├── requirements.txt
├── configs/
│   ├── dataset_config.yaml
│   └── project_config.yaml
├── data/
│   ├── raw/.gitkeep
│   └── processed/
│       ├── era5_india_daily_2024.nc          (pilot copy)
│       ├── feature_matrix_annual_anom.npz    (pilot 2024-only)
│       └── feature_matrix_monthly_anom.npz   (pilot 2024-only)
├── docs/
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── methodology.md
│   └── workflow.md
├── models/
│   ├── pca_models_and_scores.pkl             (105.67 MB — 2024 pilot)
│   └── pca_models_and_scores_2021_2025.pkl   (53.69 MB — AUTHORITATIVE)
├── outputs/
│   ├── daily_data_sample.csv
│   ├── eda/                                  (7 PNG plots)
│   └── regime_discovery/                     (13 PNGs + 4 CSVs — 2024 pilot)
├── reports/
│   ├── pca_report_2021_2025.txt
│   ├── phase9_clustering_2021_2025.md
│   ├── phase9b_independent_scientific_audit.md
│   ├── two_year_compatibility_report.txt
│   ├── archive_manifests/download_manifest.json
│   ├── clustering/                           (3 reports)
│   ├── data_quality/                         (2 reports)
│   ├── exploratory_analysis/eda_report.txt
│   ├── pca_2021_2025/                        (3 PNGs + 2 CSVs)
│   ├── preprocessing/                        (3 reports)
│   └── project_status/                       (6 reports)
├── scratch/
│   └── audit_phase9_results.py
├── src/                                      (legacy CLI wrappers + .legacy_backup/)
├── tests/                                    (9 test modules, 48 tests total)
└── weather_regimes/                          (canonical modular package)
    ├── __init__.py
    ├── core/config.py                        (PROJECT_ROOT, resolve_processed_nc)
    ├── analysis/eda.py
    ├── features/feature_matrix.py
    ├── clustering/
    │   ├── eof_pca.py
    │   ├── cluster_models.py
    │   ├── multi_year_clustering.py
    │   ├── interpret_regimes.py
    │   ├── audit_regimes.py
    │   └── season_baseline.py
    ├── ingestion/                            (download_era5, check_storage, etc.)
    └── preprocessing/                        (preprocess_yearly, validate, etc.)
```

### 2.3 Authoritative Data Artifacts on Drive D:

```
D:\ERA5_Raw_Archive\
├── raw/
│   ├── era5_india_hourly_2021.grib
│   ├── era5_india_hourly_2022.grib
│   ├── era5_india_hourly_2023.grib
│   ├── era5_india_hourly_2024.grib
│   └── era5_india_hourly_2025.grib
├── processed/
│   ├── era5_india_daily_2021.nc     (139.76 MB)
│   ├── era5_india_daily_2022.nc     (139.59 MB)
│   ├── era5_india_daily_2023.nc     (139.57 MB)
│   ├── era5_india_daily_2024.nc     (138.90 MB)
│   ├── era5_india_daily_2025.nc     (139.10 MB)
│   ├── features/
│   │   ├── feature_matrix_annual_anom_2021_2025.npz   (575.34 MB)
│   │   └── feature_matrix_monthly_anom_2021_2025.npz  (581.15 MB)
│   └── clustering_2021_2025/
│       ├── assignments/
│       │   └── cluster_assignments_2021_2025.csv       (0.19 MB)
│       ├── composites/
│       │   ├── physical_composites_Approach_A_KMeans_K4.npz  (4.42 MB)
│       │   ├── physical_composites_Approach_A_KMeans_K5.npz  (5.41 MB)
│       │   ├── physical_composites_Approach_A_Ward_K4.npz    (4.42 MB)
│       │   └── physical_composites_Approach_B_KMeans_K4.npz  (4.34 MB)
│       ├── figures/
│       │   ├── 01_clustering_metrics_comparison_2021_2025.png   (1.05 MB)
│       │   ├── 02_season_baseline_alignment_2021_2025.png       (0.46 MB)
│       │   ├── 03_population_and_yearly_robustness_2021_2025.png (0.40 MB)
│       │   ├── 04_regime_transition_matrices_2021_2025.png      (0.23 MB)
│       │   ├── 05_composites_Approach_A_KMeans_K4.png           (1.99 MB)
│       │   ├── 05_composites_Approach_A_KMeans_K5.png           (2.35 MB)
│       │   ├── 05_composites_Approach_A_Ward_K4.png             (2.00 MB)
│       │   └── 05_composites_Approach_B_KMeans_K4.png           (1.33 MB)
│       ├── metrics/
│       │   └── multi_year_clustering_metrics_summary.csv        (0.12 MB)
│       └── models/
│           └── all_fitted_clustering_models_2021_2025.pkl       (8.14 MB)
```

---

## 3. Data Artifact Schemas (For API Design)

### 3.1 Cluster Assignments CSV

**Path**: `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv`  
**Shape**: 1,826 rows × 40 columns

| Column | Type | Description |
|--------|------|-------------|
| `date` | string (YYYY-MM-DD) | Daily date from 2021-01-01 to 2025-12-31 |
| `year` | int | Calendar year |
| `month` | int | Calendar month (1–12) |
| `season` | string | IMD season label |
| `appA_K-Means_k3` … `appB_GMM_diag_k8` | int | Cluster label (0-indexed) for each of 36 experiment columns |

### 3.2 Clustering Metrics CSV

**Path**: `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv`  
**Shape**: 192 rows × 25 columns

| Column | Type | Description |
|--------|------|-------------|
| `experiment_id` | string | Unique experiment identifier |
| `anomaly_approach` | string | `Approach_A` or `Approach_B` |
| `approach_name` | string | Human-readable approach name |
| `component_choice` | string | PCA truncation level |
| `n_components` | int | Number of PCA components used |
| `algorithm` | string | `K-Means`, `Agglomerative_Ward`, `GMM_diag`, `GMM_full` |
| `k_clusters` | int | Number of clusters (3–8) |
| `silhouette_score` | float | Silhouette coefficient |
| `davies_bouldin` | float | Davies-Bouldin index |
| `calinski_harabasz` | float | Calinski-Harabasz index |
| `ari_season` | float | Adjusted Rand Index vs IMD seasons |
| `nmi_season` | float | Normalized Mutual Information vs IMD seasons |
| `min_cluster_days` / `max_cluster_days` | int | Cluster population bounds |
| `min_cluster_pct` / `max_cluster_pct` | float | Cluster percentage bounds |
| `pop_std` | float | Population standard deviation |
| `mean_persistence` | float | Mean diagonal persistence |
| `mean_duration_days` | float | Mean regime run length |
| `cluster_counts` | string (list) | Per-cluster day counts |
| `diag_persistence` | string (list) | Per-cluster diagonal persistence |
| `mean_durations` | string (list) | Per-cluster mean durations |
| `years_counts` | string (dict) | Per-year per-cluster counts |
| `seasonal_counts` | string (dict) | Per-season per-cluster counts |
| `status` | string | Experiment status (`OK`) |

### 3.3 PCA Model Archive (Pickle)

**Path**: `models/pca_models_and_scores_2021_2025.pkl`  
**Size**: 53.69 MB

| Key | Type | Shape / Value |
|-----|------|---------------|
| `pca_annual` | sklearn PCA | 75 components, EOF1 = 54.90% |
| `pca_monthly` | sklearn PCA | 75 components, EOF1 = 16.68% |
| `scores_annual` | ndarray float32 | (1826, 75) |
| `scores_monthly` | ndarray float32 | (1826, 75) |
| `lats` | ndarray float64 | (125,) |
| `lons` | ndarray float64 | (121,) |
| `times` | DatetimeIndex | 2021-01-01 to 2025-12-31 |
| `core_vars` | list[str] | 6 variable names |
| `k_targets_annual` | dict | `{75%: 8, 80%: 12, 85%: 21}` |
| `k_targets_monthly` | dict | `{75%: 36, 80%: 53, 85%: 75}` |
| `scalers_annual` | dict | Per-variable StandardScaler objects |
| `scalers_monthly` | dict | Per-variable StandardScaler objects |

### 3.4 Physical Composites NPZ

**Example**: `physical_composites_Approach_A_KMeans_K4.npz`

| Key pattern | Shape | Description |
|-------------|-------|-------------|
| `lats` | (125,) | Latitude coordinates |
| `lons` | (121,) | Longitude coordinates |
| `k_clusters` | scalar | Number of clusters (4) |
| `labels` | (1826,) | Daily cluster labels |
| `abs_{var}` | (K, 125, 121) | Absolute composite mean per regime |
| `anom_{var}` | (K, 125, 121) | Anomaly composite per regime |
| `mean_{var}` | (125, 121) | Full-period climatological mean |

**Variables**: `temperature_mean`, `temperature_min`, `temperature_max`, `relative_humidity_mean`, `precipitation_total_mm`, `wind_u_mean`, `wind_v_mean`, `wind_speed_mean`, `mean_sea_level_pressure_hpa`, `cloud_cover_mean` (11 variables × 3 types = 33 arrays + 4 metadata arrays = 37 total)

### 3.5 Clustering Figures (PNG)

8 pre-rendered PNG figures in `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\figures\`:

| Filename | Size | Content |
|----------|------|---------|
| `01_clustering_metrics_comparison_2021_2025.png` | 1.05 MB | Silhouette, DB, CH across all experiments |
| `02_season_baseline_alignment_2021_2025.png` | 0.46 MB | ARI/NMI vs IMD seasons |
| `03_population_and_yearly_robustness_2021_2025.png` | 0.40 MB | Cluster sizes and inter-annual stability |
| `04_regime_transition_matrices_2021_2025.png` | 0.23 MB | Daily transition probability matrices |
| `05_composites_Approach_A_KMeans_K4.png` | 1.99 MB | Spatial composite maps (recommended) |
| `05_composites_Approach_A_KMeans_K5.png` | 2.35 MB | K=5 exploratory composites |
| `05_composites_Approach_A_Ward_K4.png` | 2.00 MB | Ward K=4 alternative composites |
| `05_composites_Approach_B_KMeans_K4.png` | 1.33 MB | Approach B composites |

### 3.6 PCA Figures (PNG) and EDA Figures (PNG)

**PCA** (in `reports/pca_2021_2025/`):
- `01_pca_scree_and_cumulative_variance_2021_2025.png`
- `02_eof_spatial_patterns_annual_2021_2025.png`
- `03_eof_spatial_patterns_monthly_2021_2025.png`

**EDA** (in `outputs/eda/`): 7 plots covering correlation, climatology, spatial composites, extremes, distributions.

**Pilot regime discovery** (in `outputs/regime_discovery/`): 13 PNGs from the 2024-only pilot.

---

## 4. Dependency Assessment

### 4.1 Currently Installed (venv)

| Package | Version | Required By |
|---------|---------|-------------|
| numpy | 2.5.4 | Data loading, array ops |
| pandas | 3.1.1 | CSV reading, time series |
| scikit-learn | 1.9.1 | PCA objects in pickle |
| scipy | 1.18.1 | Statistical computations |
| matplotlib | 3.11.2 | On-the-fly plot generation |
| seaborn | 0.13.2 | Enhanced visualizations |
| xarray | 2026.9.0 | NetCDF reading |
| netCDF4 | 1.7.5.1.post1 | NetCDF engine |
| PyYAML | 6.0.3 | Config loading |
| Jinja2 | 3.1.6 | Template rendering |
| httpx | 0.28.1 | HTTP client (available) |
| Pillow | 13.0.0 | Image handling |
| tqdm | 4.70.1 | Progress bars |

### 4.2 Must Install for Phase 10B

| Package | Purpose | Estimated Size |
|---------|---------|----------------|
| `fastapi` | REST API framework | ~1 MB |
| `uvicorn[standard]` | ASGI server | ~2 MB |
| `pydantic` | Request/response models | ~3 MB |
| `python-multipart` | Form data support | <1 MB |

> [!NOTE]
> `starlette` (FastAPI's underlying ASGI toolkit) and `anyio` (4.16.0) are already
> installed. Only `fastapi`, `uvicorn`, and `pydantic` need adding.

### 4.3 Node.js Availability

| Tool | Version | Status |
|------|---------|--------|
| Node.js | v26.13.1 | ✅ Available |
| npm | 11.20.0 | ✅ Available |
| npx | 11.20.0 | ✅ Available |

React + Vite frontend can be scaffolded immediately with `npm create vite@latest`.

---

## 5. Application Architecture

### 5.1 Directory Structure

```
Weather_Regime_Discovery/
├── webapp/                              ← NEW: web application root
│   ├── backend/
│   │   ├── __init__.py
│   │   ├── main.py                      (FastAPI app, CORS, lifespan)
│   │   ├── config.py                    (data paths, constants)
│   │   ├── data_loader.py               (singleton data cache)
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── dashboard.py             (/api/dashboard/*)
│   │   │   ├── regimes.py               (/api/regimes/*)
│   │   │   ├── maps.py                  (/api/maps/*)
│   │   │   ├── explorer.py              (/api/explorer/*)
│   │   │   ├── transitions.py           (/api/transitions/*)
│   │   │   └── performance.py           (/api/performance/*)
│   │   └── schemas.py                   (Pydantic response models)
│   └── frontend/                        (Vite + React SPA)
│       ├── package.json
│       ├── vite.config.js
│       ├── index.html
│       ├── public/
│       └── src/
│           ├── main.jsx
│           ├── App.jsx
│           ├── api/client.js            (Axios/fetch wrapper)
│           ├── components/
│           │   ├── Layout.jsx           (Navbar, sidebar, footer)
│           │   ├── IndiaMap.jsx          (Leaflet base map)
│           │   ├── RegimeCalendar.jsx    (Timeline heatmap)
│           │   ├── MetricsChart.jsx      (Plotly comparison chart)
│           │   └── TransitionMatrix.jsx  (D3/Plotly heatmap)
│           ├── pages/
│           │   ├── Dashboard.jsx
│           │   ├── InteractiveMaps.jsx
│           │   ├── DateExplorer.jsx
│           │   ├── RegimeAnalytics.jsx
│           │   ├── TransitionAnalysis.jsx
│           │   └── ModelPerformance.jsx
│           └── hooks/
│               └── useApi.js            (React Query / SWR hook)
```

### 5.2 Architecture Diagram

```mermaid
flowchart LR
    subgraph Browser["Browser (React SPA)"]
        UI["React 19 + Vite"]
        Leaflet["Leaflet.js Maps"]
        Plotly["Plotly.js Charts"]
    end

    subgraph Server["Backend (FastAPI)"]
        API["FastAPI + Uvicorn"]
        Cache["Singleton Data Cache"]
        Loader["data_loader.py"]
    end

    subgraph Storage["Storage (Read-Only)"]
        CSV["Assignments CSV"]
        Metrics["Metrics CSV"]
        NPZ["Composites NPZ"]
        PKL["PCA Pickle"]
        PNG["Pre-rendered PNGs"]
        NC["NetCDF Daily Files"]
    end

    UI -->|HTTP/JSON| API
    API --> Cache
    Cache --> Loader
    Loader --> CSV
    Loader --> Metrics
    Loader --> NPZ
    Loader --> PKL
    Loader --> PNG
    Loader -.->|on-demand| NC
```

### 5.3 Data Flow Principles

1. **Read-only access**: The backend NEVER writes to any data artifact.
2. **Singleton cache**: All CSVs, NPZs, and the PCA pickle are loaded once at startup into an in-memory cache (~80 MB).
3. **Large files stay on D:**: No data is copied from D: to C:. The backend reads directly from D:.
4. **On-demand NetCDF**: Individual daily spatial snapshots from yearly NetCDFs are loaded lazily (not cached in full).
5. **Pre-rendered PNG serving**: Existing scientific figures are served as static files, not regenerated.
6. **CORS**: Backend allows `http://localhost:5173` (Vite dev server).

---

## 6. API Endpoint Specification

### 6.1 Dashboard Endpoints

| Method | Path | Source | Response |
|--------|------|--------|----------|
| GET | `/api/dashboard/summary` | Assignments CSV + Metrics CSV + PCA PKL | Project overview: year range, total days, recommended model info, regime count, top-level metrics |
| GET | `/api/dashboard/regime-calendar` | Assignments CSV | `{dates: [...], labels: [...], seasons: [...]}` for the recommended Approach A K-Means K=4 |
| GET | `/api/dashboard/yearly-counts` | Assignments CSV | Per-year per-regime day counts for the recommended model |

### 6.2 Interactive Map Endpoints

| Method | Path | Query Params | Source | Response |
|--------|------|--------------|--------|----------|
| GET | `/api/maps/composite` | `model`, `variable`, `regime`, `type` | Composites NPZ | `{lats: [], lons: [], data: [[]], unit: ""}` |
| GET | `/api/maps/daily-snapshot` | `date`, `variable` | NetCDF | `{lats: [], lons: [], data: [[]], date: ""}` |
| GET | `/api/maps/available-models` | — | Composites dir | List of available composite model IDs |
| GET | `/api/maps/available-variables` | — | Config | List of plottable variables |

**Composite query parameters**:
- `model`: `Approach_A_KMeans_K4` | `Approach_A_KMeans_K5` | `Approach_A_Ward_K4` | `Approach_B_KMeans_K4`
- `variable`: `temperature_mean` | `precipitation_total_mm` | `wind_u_mean` | `wind_v_mean` | `mean_sea_level_pressure_hpa` | `relative_humidity_mean` | …
- `regime`: 0–3 (or 0–4 for K5)
- `type`: `abs` | `anom` | `mean`

### 6.3 Date Explorer Endpoints

| Method | Path | Query Params | Source | Response |
|--------|------|--------------|--------|----------|
| GET | `/api/explorer/date` | `date` | Assignments CSV + NetCDF | Regime label, season, all experiment labels for that date |
| GET | `/api/explorer/range` | `start`, `end` | Assignments CSV | Daily regime labels for date range |
| GET | `/api/explorer/search` | `regime`, `season`, `year` | Assignments CSV | Filtered list of matching dates |

### 6.4 Regime Analytics Endpoints

| Method | Path | Query Params | Source | Response |
|--------|------|--------------|--------|----------|
| GET | `/api/regimes/metrics` | `approach`, `algorithm`, `k` | Metrics CSV | Filtered clustering metrics |
| GET | `/api/regimes/metrics/compare` | `ids[]` | Metrics CSV | Side-by-side comparison of selected experiments |
| GET | `/api/regimes/population` | `model` | Assignments CSV | Cluster sizes, percentages, seasonal breakdown |
| GET | `/api/regimes/seasonal-alignment` | `model` | Metrics CSV + Assignments CSV | ARI, NMI, contingency table |

### 6.5 Transition Analysis Endpoints

| Method | Path | Query Params | Source | Response |
|--------|------|--------------|--------|----------|
| GET | `/api/transitions/matrix` | `model` | Assignments CSV | `{matrix: [[]], labels: [], persistence: []}` |
| GET | `/api/transitions/durations` | `model` | Assignments CSV | Per-regime mean/median/max run durations |
| GET | `/api/transitions/timeline` | `model`, `year` | Assignments CSV | Daily regime sequence for one year |

### 6.6 Model Performance Endpoints

| Method | Path | Query Params | Source | Response |
|--------|------|--------------|--------|----------|
| GET | `/api/performance/pca-variance` | `approach` | PCA PKL | `{components: [], explained_variance: [], cumulative: []}` |
| GET | `/api/performance/pca-eof-patterns` | `approach`, `component` | PCA PKL | EOF spatial loading pattern (125×121) |
| GET | `/api/performance/clustering-comparison` | — | Metrics CSV | All 192 experiments for comparison chart |
| GET | `/api/performance/robustness` | `model` | Metrics CSV | Inter-annual stability metrics |

### 6.7 Static File Serving

| Method | Path | Source |
|--------|------|--------|
| GET | `/api/figures/clustering/{filename}` | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\figures\` |
| GET | `/api/figures/pca/{filename}` | `reports\pca_2021_2025\` |
| GET | `/api/figures/eda/{filename}` | `outputs\eda\` |
| GET | `/api/figures/regime-discovery/{filename}` | `outputs\regime_discovery\` |

---

## 7. Frontend Page Designs

### 7.1 Page 1 — Dashboard

**Route**: `/`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  SIH26069 Weather Regime Discovery — India (2021–25)│
├─────────┬───────────────────────────────────────────┤
│ Sidebar │  ┌──────────┬──────────┬──────────┐       │
│         │  │ 4 Regimes│ 1826 Days│ 5 Years  │       │
│ Nav     │  └──────────┴──────────┴──────────┘       │
│ Links   │  ┌────────────────────────────────┐       │
│         │  │ Regime Calendar (5-year strip) │       │
│         │  │ Color-coded day-by-day heatmap │       │
│         │  └────────────────────────────────┘       │
│         │  ┌──────────────┬─────────────────┐       │
│         │  │ Regime Pie   │ Yearly Bar Chart│       │
│         │  │  R1: 12.71%  │  2021 2022 ...  │       │
│         │  │  R2: 39.21%  │                 │       │
│         │  │  R3: 29.41%  │                 │       │
│         │  │  R4: 18.67%  │                 │       │
│         │  └──────────────┴─────────────────┘       │
└─────────┴───────────────────────────────────────────┘
```

**Key widgets**:
- Summary statistics cards (regime count, total days, Silhouette score)
- Five-year regime calendar heatmap (1826 cells color-coded by regime)
- Regime population donut/pie chart
- Per-year stacked bar chart showing regime distribution stability

### 7.2 Page 2 — Interactive Maps

**Route**: `/maps`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  Controls: [Model ▼] [Variable ▼] [Regime ▼] [Type]│
├─────────────────────────────────────────────────────┤
│                                                     │
│        ┌────────────────────────────────┐            │
│        │                               │            │
│        │   Leaflet Map of India         │            │
│        │   with heatmap overlay         │            │
│        │   (125×121 grid cell data)     │            │
│        │                               │            │
│        │   Color scale legend           │            │
│        └────────────────────────────────┘            │
│                                                     │
│  ┌──────────────────────────────────────────────┐   │
│  │ 2×2 or 1×4 small multiples:                  │   │
│  │ All regimes side-by-side for selected var     │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

**Features**:
- Leaflet.js base map with India boundary
- GridLayer or ImageOverlay for 125×121 composite data
- Dropdown selectors: model, variable, regime, absolute/anomaly
- Side-by-side multi-regime comparison view
- Color scale with physical units

### 7.3 Page 3 — Date Explorer

**Route**: `/explorer`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  Date Picker: [2021-01-01] to [2025-12-31]          │
│  Filters: [Season ▼] [Year ▼] [Regime ▼]           │
├─────────────────────────────────────────────────────┤
│  Selected: 2024-06-15                               │
│  ┌──────────────────────────────────────────────┐   │
│  │ Season: Southwest Monsoon (JJAS)             │   │
│  │ Regime (K-Means K=4): R2 — Monsoon           │   │
│  │ All experiment labels: [table of 36 columns] │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │ Daily Spatial Snapshot (from NetCDF)          │   │
│  │ [Variable ▼] → map overlay                   │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

**Features**:
- Calendar date picker covering 2021–2025
- Shows regime assignment for selected date across all 36 experiments
- Optional: daily spatial field snapshot from NetCDF (lazy load)
- Filter and search: find all dates matching a regime/season/year

### 7.4 Page 4 — Regime Analytics

**Route**: `/analytics`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  Controls: [Approach ▼] [Algorithm ▼] [K ▼]        │
├─────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────┐   │
│  │ Clustering Metrics Comparison                │   │
│  │ Scatter/bar: Silhouette, DB, CH, ARI, NMI    │   │
│  │ across experiments                           │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────┬───────────────────────────────┐   │
│  │ Regime       │ Season × Regime Contingency   │   │
│  │ Population   │ Heatmap                       │   │
│  │ Bar Chart    │                               │   │
│  └──────────────┴───────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │ Pre-rendered Figure Viewer (PNG)             │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

**Features**:
- Interactive Plotly scatter/bar chart of all 192 experiments
- Filter by approach, algorithm, K
- Selected experiment detail panel with all 25 metrics
- Pre-rendered figure gallery

### 7.5 Page 5 — Transition Analysis

**Route**: `/transitions`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  Controls: [Model ▼] [Year ▼ or All]               │
├─────────────────────────────────────────────────────┤
│  ┌──────────────────────────────────────────────┐   │
│  │ Transition Probability Matrix (K×K heatmap)  │   │
│  │ Diagonal = persistence, off-diag = switches  │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │ Regime Duration Statistics                   │   │
│  │ Box plots per regime: run length distribution│   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │ Annual Timeline Strip                        │   │
│  │ [2021] [2022] [2023] [2024] [2025]           │   │
│  │ day-by-day color strip per year              │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

**Features**:
- Interactive K×K transition probability heatmap
- Regime persistence percentages (91.8% min for K-Means K=4)
- Run duration box plots per regime
- Year-by-year regime timeline strips

### 7.6 Page 6 — Model Performance

**Route**: `/performance`

**Layout**:
```
┌─────────────────────────────────────────────────────┐
│  Tabs: [PCA] [Clustering] [Robustness]              │
├─────────────────────────────────────────────────────┤
│  PCA Tab:                                           │
│  ┌──────────────────────────────────────────────┐   │
│  │ Scree Plot + Cumulative Variance             │   │
│  │ Approach A: EOF1=54.90%, 8 PCs → 75%         │   │
│  │ Approach B: EOF1=16.68%, 36 PCs → 75%        │   │
│  └──────────────────────────────────────────────┘   │
│  ┌──────────────────────────────────────────────┐   │
│  │ EOF Spatial Patterns (top 3 modes)           │   │
│  │ [Component ▼] → India map overlay            │   │
│  └──────────────────────────────────────────────┘   │
│  Clustering Tab: 192-experiment parallel coords    │
│  Robustness Tab: Inter-annual std dev analysis     │
└─────────────────────────────────────────────────────┘
```

**Features**:
- Interactive scree plot with explained variance
- EOF spatial loading patterns on India map
- 192-experiment parallel coordinates or scatter matrix
- Inter-annual robustness analysis

---

## 8. Backend Implementation Plan

### 8.1 `config.py` — Centralized Paths

```python
# webapp/backend/config.py
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
ARCHIVE_ROOT = Path(r"D:\ERA5_Raw_Archive")

# Data paths (read-only)
ASSIGNMENTS_CSV = ARCHIVE_ROOT / "processed" / "clustering_2021_2025" / "assignments" / "cluster_assignments_2021_2025.csv"
METRICS_CSV = ARCHIVE_ROOT / "processed" / "clustering_2021_2025" / "metrics" / "multi_year_clustering_metrics_summary.csv"
COMPOSITES_DIR = ARCHIVE_ROOT / "processed" / "clustering_2021_2025" / "composites"
FIGURES_DIR = ARCHIVE_ROOT / "processed" / "clustering_2021_2025" / "figures"
PROCESSED_NC_DIR = ARCHIVE_ROOT / "processed"
PCA_PKL = PROJECT_ROOT / "models" / "pca_models_and_scores_2021_2025.pkl"
PCA_FIGURES_DIR = PROJECT_ROOT / "reports" / "pca_2021_2025"
EDA_FIGURES_DIR = PROJECT_ROOT / "outputs" / "eda"
REGIME_FIGURES_DIR = PROJECT_ROOT / "outputs" / "regime_discovery"

# Recommended model
RECOMMENDED_MODEL = "Approach_A_KMeans_K4"
RECOMMENDED_LABEL_COLUMN = "appA_K-Means_k4"
```

### 8.2 `data_loader.py` — Singleton Cache

```python
# webapp/backend/data_loader.py
# Loads all lightweight artifacts once at startup.
# Composites and PCA loaded lazily or at startup (~80 MB total).
# NetCDF files loaded on-demand per date query.

class DataCache:
    assignments_df: pd.DataFrame     # 1826 × 40, ~0.3 MB
    metrics_df: pd.DataFrame         # 192 × 25, ~0.2 MB
    composites: dict[str, dict]      # 4 NPZ files, ~18 MB
    pca_data: dict                   # PCA pickle, ~54 MB
    _instance: "DataCache" = None    # Singleton

    @classmethod
    def get(cls) -> "DataCache": ...

    def get_daily_snapshot(self, date: str, variable: str) -> np.ndarray:
        """Load a single (125, 121) slice from yearly NetCDF."""
        ...
```

### 8.3 `main.py` — FastAPI Application

```python
# webapp/backend/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load data cache at startup
    DataCache.initialize()
    yield

app = FastAPI(
    title="SIH26069 Weather Regime Discovery",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], ...)
app.include_router(dashboard_router, prefix="/api/dashboard")
app.include_router(regimes_router, prefix="/api/regimes")
app.include_router(maps_router, prefix="/api/maps")
app.include_router(explorer_router, prefix="/api/explorer")
app.include_router(transitions_router, prefix="/api/transitions")
app.include_router(performance_router, prefix="/api/performance")
```

---

## 9. Frontend Implementation Plan

### 9.1 Scaffolding

```bash
cd webapp
npm create vite@latest frontend -- --template react
cd frontend
npm install react-router-dom@7 leaflet react-leaflet plotly.js react-plotly.js
npm install @tanstack/react-query axios
npm install -D tailwindcss @tailwindcss/vite
```

### 9.2 Key Libraries

| Library | Version | Purpose |
|---------|---------|---------|
| React | 19 | UI framework |
| React Router | 7 | Client-side routing |
| Vite | 6 | Build tool and dev server |
| Leaflet + react-leaflet | 1.9 / 5 | India map rendering |
| Plotly.js + react-plotly.js | 3 / 8 | Interactive charts |
| TanStack React Query | 5 | Server-state caching |
| Axios | 1 | HTTP client |
| Tailwind CSS | 4 | Utility-first styling |

### 9.3 Vite Dev Proxy

```javascript
// vite.config.js
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://localhost:8000'
    }
  }
})
```

---

## 10. Implementation Sequence

### Phase 10B-1: Backend Foundation (Priority: HIGH)

1. Install `fastapi`, `uvicorn[standard]`, `pydantic` into venv
2. Create `webapp/backend/` directory structure
3. Implement `config.py` with all data paths
4. Implement `data_loader.py` with singleton cache
5. Implement `main.py` with CORS and lifespan
6. Implement `schemas.py` with Pydantic models
7. Verify: `uvicorn webapp.backend.main:app --reload` starts on port 8000

### Phase 10B-2: Dashboard & Core API (Priority: HIGH)

1. Implement `routers/dashboard.py` — 3 endpoints
2. Implement `routers/regimes.py` — 4 endpoints
3. Implement `routers/transitions.py` — 3 endpoints
4. Implement static figure serving
5. Verify: all endpoints return valid JSON from real data

### Phase 10B-3: Map & Explorer API (Priority: HIGH)

1. Implement `routers/maps.py` — composite and daily snapshot endpoints
2. Implement `routers/explorer.py` — date lookup and search
3. Implement `routers/performance.py` — PCA and clustering comparison
4. Verify: composite data returned as correct 2D arrays

### Phase 10B-4: Frontend Foundation (Priority: HIGH)

1. Scaffold React + Vite project
2. Install dependencies (router, leaflet, plotly, tailwind)
3. Implement `Layout.jsx` with navigation sidebar
4. Implement `Dashboard.jsx` with summary cards and calendar heatmap
5. Verify: frontend loads at localhost:5173, proxies to backend

### Phase 10B-5: Interactive Maps & Remaining Pages (Priority: MEDIUM)

1. Implement `InteractiveMaps.jsx` with Leaflet composites
2. Implement `DateExplorer.jsx` with date picker and regime table
3. Implement `RegimeAnalytics.jsx` with Plotly comparison charts
4. Implement `TransitionAnalysis.jsx` with transition heatmap
5. Implement `ModelPerformance.jsx` with PCA scree plots

### Phase 10B-6: Integration & Polish (Priority: MEDIUM)

1. Connect all pages to live API data
2. Add loading states, error handling, responsive design
3. Test all pages with real 5-year data
4. Performance optimization (lazy loading, pagination)

---

## 11. Launch Instructions

### Development Mode

**Terminal 1 — Backend**:
```powershell
cd C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery
.\venv\Scripts\activate
uvicorn webapp.backend.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 — Frontend**:
```powershell
cd C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery\webapp\frontend
npm run dev
```

**Access**: Open `http://localhost:5173` in browser.

### Production Build

```powershell
# Build frontend
cd webapp\frontend
npm run build

# Serve built frontend from FastAPI
# (mount webapp/frontend/dist as static files at /)
uvicorn webapp.backend.main:app --host 0.0.0.0 --port 8000
```

**Access**: Open `http://localhost:8000` in browser.

---

## 12. Risk Assessment

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| PCA pickle load time (~54 MB) | Medium | Load once at startup in lifespan handler; singleton cache |
| Composite NPZ load time (~18 MB total) | Low | Pre-load all 4 composites at startup |
| Daily NetCDF snapshot latency | Medium | Lazy xarray open with `chunks={}`, single-day sel; cache recent |
| CORS issues in development | Low | Explicit `allow_origins` in FastAPI middleware |
| Drive D: not mounted | Low | Startup health check; clear error message |
| Memory usage (~80 MB data) | Low | Well within system RAM; float32 arrays |
| Browser rendering 125×121 grid on map | Medium | Use ImageOverlay (raster) rather than 15,125 individual markers |

---

## 13. Verification Checklist

- [x] Complete project structure inspected
- [x] All 15 authoritative data artifacts located with exact paths and sizes
- [x] All artifact schemas documented (CSV columns, NPZ keys, PKL structure)
- [x] FastAPI/Uvicorn NOT installed — must add in Phase 10B
- [x] Node.js v26.13.1 and npm 11.20.0 available
- [x] 6 application pages designed with wireframes
- [x] 24 API endpoints specified with paths, params, sources, and response types
- [x] Static figure serving designed for 4 figure directories
- [x] Implementation sequence defined in 6 sub-phases
- [x] Launch instructions provided for dev and production
- [x] No code implemented — inspection and design only
- [x] No data files modified or duplicated
- [x] Large files remain on Drive D:

---

**Next step**: Await user approval, then proceed with Phase 10B implementation.
