# SIH26069 — API Architecture

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**API Title & Version:** `SIH26069 Weather Regime Discovery API` (`1.0.0`)  
**Scope:** Retrospective research API serving verified `2021–2025` (`1,826`-day) ERA5 weather regime outputs (not an operational forecasting service)  

---

## 1. Application Entry Point and Router Registration

Implemented in `backend/app/main.py` using FastAPI (`0.165.0`) and Pydantic (`2.14.4`):

- **Lifespan Management (`@asynccontextmanager lifespan`):** Calls `DataCache.get().initialize()` once at startup to load CSV and PCA artifacts into memory. If required files are missing, logs a `FileNotFoundError` and enters `DEGRADED` mode rather than crashing startup.
- **CORS Middleware:** Allows `CORS_ORIGINS` (`http://localhost:5173`, `http://localhost:3000`, `http://127.0.0.1:5173`, `http://127.0.0.1:3000`), `allow_credentials=True`, `allow_methods=["GET"]`, `allow_headers=["*"]`.
- **Router Registration:** Mounts seven routers from `backend/app/routers/` under the `/api` prefix: `health`, `dataset`, `regimes`, `daily`, `transitions`, `composites`, and `models`. Also defines three static PNG figure routes directly in `main.py` (`/api/figures/clustering/{filename}`, `/api/figures/pca/{filename}`, `/api/figures/eda/{filename}`), plus `/`, `/docs`, `/redoc`, and `/openapi.json`.

### Request Flow Diagram

```mermaid
flowchart LR
    B["Browser / UI Page\n(6 React Pages)"]
    AC["Frontend API Client\nfrontend/src/services/api.js\n(fetch via /api proxy or VITE_API_BASE_URL)"]
    VP["Vite Dev/Preview Proxy\nlocalhost:5173/api -> 127.0.0.1:8000/api"]
    FA["FastAPI App & Routers\nbackend/app/main.py\nbackend/app/routers/*.py"]
    PY["Pydantic Validation\nbackend/app/schemas/responses.py"]
    DC["DataCache Singleton\nbackend/app/core/data_loader.py"]
    MEM["Startup Memory (~55 MB)\nassignments_df · metrics_df · pca_data"]
    DISK["Lazy / Static Reads (D: & C:)\nphysical_composites_*.npz\nclustering / pca / eda .png"]

    B --> AC
    AC -->|dev/preview| VP --> FA
    AC -.->|direct CORS| FA
    FA --> PY
    FA --> DC
    DC --> MEM
    DC -->|lazy NPZ lock| DISK
    FA -->|FileResponse image/png| DISK
```

---

## 2. Complete HTTP Endpoint Reference

Every route, parameter, default, and Pydantic response model confirmed directly in `backend/app/main.py`, `backend/app/routers/*.py`, and `backend/app/schemas/responses.py`:

| Method | Exact Path | Query / Path Parameters | Response Model (`responses.py`) | Source Data / Behavior |
|---|---|---|---|---|
| `GET` | `/` | None | Untyped JSON (`include_in_schema=False`) | Returns `{"message", "docs", "health"}` links. |
| `GET` | `/api/health` | None | `HealthResponse` | Calls `validate_required_artifacts()` -> `status` (`"healthy"` / `"degraded"`), `project` (`"SIH26069"`), `version`, `data_artifacts` (`ArtifactStatus`: 6 booleans), `timestamp` (UTC ISO). |
| `GET` | `/api/dataset` | None | `DatasetResponse` | Static domain/time/model metadata from `config.py`: `project_name`, `problem_id`, `organization`, `domain` (`DomainInfo`: `125×121`, `0.25°`, `6..37°N`, `68..98°E`), `time_range` (`TimeRangeInfo`: `2021-01-01..2025-12-31`, `total_days: 1826`), `variables_daily` (`11`), `variables_core_pca` (`6`), `primary_model` (`PrimaryModelInfo`). |
| `GET` | `/api/regimes` | None | `RegimeListResponse` | `model_id` (`"Approach_A_KMeans_K4"`), `n_regimes` (`4`), `total_days` (`1826`), `regimes` (`list[RegimeInfo]`: `regime_id`, `regime_name`, `days`, `percentage`, `dominant_season`). |
| `GET` | `/api/regimes/distribution` | None | `RegimeDistributionResponse` | Adds `yearly_distribution` (`dict[str, list[int]]` for `2021..2025`) and `seasonal_distribution` (`dict[str, list[int]]` for 4 IMD seasons) to regime summary. |
| `GET` | `/api/daily/{target_date}` | Path `target_date: date` (`YYYY-MM-DD`) | `DailyResponse` | `date`, `year`, `month`, `season`, `primary_regime` (`PrimaryRegimeInfo`: `regime_id`, `regime_name`, `dominant_season`), `all_experiments` (`dict[str, int]`, 36 candidate columns). |
| `GET` | `/api/regimes/transitions` | None | `TransitionResponse` | `model_id`, `n_regimes`, `regime_names`, `transition_counts` (`4×4` ints), `transition_probabilities` (`4×4` row-normalized floats), `persistence` (`list[float]`), `mean_duration_days` (`list[float]`), `total_transitions` (`1825`). |
| `GET` | `/api/regimes/composites` | None | `CompositeListResponse` | `available_models` (`list[str]` discovered from `D:\...\composites\physical_composites_*.npz`). |
| `GET` | `/api/regimes/{regime_id}/composites` | Path `regime_id: int`; Query `model: str = "Approach_A_KMeans_K4"` | `CompositeResponse` | `model_id`, `regime_id`, `regime_name`, `lats` (`125`), `lons` (`121`), `variables` (`dict[str, CompositeVariableData]`: `absolute` `[125][121]`, `anomaly` `[125][121]`, `unit`). *(Includes 10 variables present in NPZ.)* |
| `GET` | `/api/models/pca` | None | `PCAResponse` | `approach_a` (`Optional[PCAApproachSummary]`), `approach_b` (`Optional[PCAApproachSummary]`), `core_vars` (`list[str]`), `time_range` (`Optional[dict[str, Any]]`). Summary fields: `approach_name`, `n_components`, `explained_variance_ratio`, `cumulative_variance`, `eof1_variance`, `k_targets`. |
| `GET` | `/api/models/metrics` | Query `include_all: bool = False` | `MetricsResponse` | `primary_model` (`Optional[dict]`), `total_experiments` (`192`), `all_experiments` (`Optional[list[dict]]`, populated only when `include_all=true`). |
| `GET` | `/api/figures/clustering/{filename}` | Path `filename: str` | `FileResponse` (`image/png`) | Serves PNG from `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\figures\`. |
| `GET` | `/api/figures/pca/{filename}` | Path `filename: str` | `FileResponse` (`image/png`) | Serves PNG from `reports/pca_2021_2025/`. |
| `GET` | `/api/figures/eda/{filename}` | Path `filename: str` | `FileResponse` (`image/png`) | Serves PNG from `outputs/eda/`. |

*(Note: `REGIME_FIGURES_DIR` is imported in `main.py:27`, and `DataCache.get_daily_snapshot()` exists in `data_loader.py:417–451`, but neither has a registered HTTP route.)*

---

## 3. DataCache, Composite Loading, and Static Figure Responsibilities

- **`DataCache` (`backend/app/core/data_loader.py`):** Uses double-checked locking (`_lock`) for singleton instantiation and `_composites_lock` for lazy `.npz` caching. Startup initializes `assignments_df`, `metrics_df`, and `pca_data` (`~55 MB` RAM). Transition counts/probabilities (`get_transition_matrix()`) and yearly/seasonal distributions (`get_regime_distribution()`) are computed dynamically in memory from `assignments_df` column `appA_K-Means_k4`.
- **Physical Composite Loading (`routers/composites.py`):** Iterates over `FEATURES_DAILY`, selects variables containing both `abs_{var_name}` and `anom_{var_name}` inside the cached NPZ (`10` variables; `dewpoint_mean` is absent from composite `.npz` files), extracts `[regime_id]` slice (`125×121`), sanitizes non-finite values via `_sanitize_array()`, and attaches `unit` from `VARIABLE_UNITS`.
- **Static Figure Serving (`main.py:95–132`):** Uses Starlette `FileResponse` (`media_type="image/png"`) strictly on allow-listed directories with filename extension and path-separator guards.

---

## 4. Error Responses and Input Validation

| Condition | HTTP Status | Source / Detail |
|---|---|---|
| Startup artifact missing (`assignments_df`, `metrics_df`, or `pca_data` unset) | `503` | `regimes.py`, `transitions.py`, `models.py` (`DataCache` unavailable) |
| `target_date` outside `2021-01-01..2025-12-31` | `400` | `daily.py:27–34` |
| `target_date` malformed string | `422` | FastAPI `date` path validation |
| Valid date absent in CSV (`rows.empty`) | `404` | `daily.py:39–43` |
| `regime_id < 0` or `regime_id >= 4` | `400` | `composites.py:50–57` |
| Unknown composite `model` parameter | `404` | `composites.py:62–66` |
| Figure filename non-`.png` or contains `/`, `\`, `..` | `400` | `main.py` figure handlers (`%2F` traversal returns `400` or `404`) |
| Valid `.png` figure missing on disk | `404` | `main.py` figure handlers |

---

## 5. Frontend API Client & Local Proxy Behavior

- **Client (`frontend/src/services/api.js`):** Defines `ENV_BASE = import.meta.env.VITE_API_BASE_URL?.trim().replace(/\/$/, '')` and ``BASE_URL = ENV_BASE ? `${ENV_BASE}/api` : '/api'``. Every endpoint call uses native `fetch` with `Accept: application/json`, parsing JSON error `detail` on `!res.ok` and throwing `Error(detail)` to TanStack Query.
- **Mapping to Pages:**
  - `AppLayout` → `getHealth()` (`/api/health`)
  - `Dashboard` → `getDataset()`, `getDistribution()`, `getMetrics()`
  - `Interactive Weather Map` → `getComposite(selectedRegime)` (`/api/regimes/{id}/composites?model=Approach_A_KMeans_K4`) + `figureUrl('clustering', ...)`
  - `Daily Regime Explorer` → `getDaily(selectedDate)` (`/api/daily/{date}`)
  - `Regime Analytics` → `getDistribution()` + `figureUrl('clustering', ...)`
  - `Transition Analysis` → `getTransitions()` + `figureUrl('clustering', ...)`
  - `Model Performance` → `getPCA()`, `getMetrics(true)` (`?include_all=true`) + `figureUrl('clustering'|'pca', ...)`
- **Local URL & Proxy (`frontend/vite.config.js`):** Serving via `npm run dev` or `npm run preview` at `http://localhost:5173` proxies all `/api/*` paths to `http://127.0.0.1:8000` (`changeOrigin: true`). Standalone static hosting using `VITE_API_BASE_URL` (documented in `frontend/.env.example`) requires matching origins in backend `CORS_ORIGINS`.

---

## 6. Known Defect Disclosure and Current API Limitations

1. **Mandatory Open Defect — Temperature Unit Metadata Mismatch (`°C` Values Tagged as `"K"`):**
   - Underlying NetCDF and physical composite `.npz` arrays store `temperature_mean`, `temperature_min`, and `temperature_max` in **degrees Celsius (`°C`)** (from `- 273.15` conversion in `preprocess_yearly.py`).
   - However, `VARIABLE_UNITS` in `backend/app/core/config.py:105–109` and `VARIABLE_META` in `frontend/src/utils/regimes.js:59–63` label those variables `"K"`, and `backend/tests/test_endpoints.py:270` asserts `"K"`.
   - Consequently, `GET /api/regimes/{regime_id}/composites` returns **raw Celsius arrays with `"unit": "K"`**, and `ColorLegend` on `Interactive Weather Map` (`MapPage.jsx`) renders incorrect `"K"` labels alongside Celsius values. This defect is intentionally left unmodified in Phase 11D.
2. **Other API Limitations:**
   - Read-only `GET` API with no authentication, rate limiting, pagination on `/api/models/metrics?include_all=true`, or query-level variable filtering on `/api/regimes/{id}/composites` (`~7 MB` JSON when returning all 10 `125×121` variables).
   - No active HTTP endpoint exposes daily NetCDF snapshots (`DataCache.get_daily_snapshot()`) or `outputs/regime_discovery/` legacy pilot figures (`REGIME_FIGURES_DIR`).
   - `getCompositeList()` (`api.js:31`) and `axios` (`package.json`) are defined/installed but unused by current frontend pages.
