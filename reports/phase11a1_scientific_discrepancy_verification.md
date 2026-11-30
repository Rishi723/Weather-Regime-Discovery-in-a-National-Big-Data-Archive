# Phase 11A.1 — Scientific Weighting, Unit & Documentation Scope Verification (SIH26069)

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069` · Ministry of Earth Sciences)  
**Project Root:** `C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery`  
**Audit Date:** 2026-11-29  
**Audit Mode:** Strictly read-only inspection (no source code, data, model, config, or existing documentation modified)

---

## Executive Summary

1. **Issue 1 (Latitude Weighting): RESOLVED — `sqrt(cos(latitude))` is used everywhere in code and stored matrices.**
   - [weather_regimes/features/feature_matrix.py](file:///C:/Users/kodavalisravya/OneDrive/Desktop/U.S.L/Weather_Regime_Discovery/weather_regimes/features/feature_matrix.py) multiplies standardized anomalies by `np.sqrt(np.cos(np.radians(latitudes)))` **once** before PCA, consistently for both Approach A and Approach B.
   - Direct bitwise verification against `D:\ERA5_Raw_Archive\processed\features\feature_matrix_annual_anom_2021_2025.npz` confirms `max_abs_diff = 0.00e+00` versus `(anom / sigma) * sqrt(cos(lat))` (and `0.608` error versus `cos(lat)`).
   - **No scientific results or metrics are affected.** Only the earlier summary prose describing the weighting as $\cos(\phi)$ instead of $\sqrt{\cos(\phi)}$ needs correction.

2. **Issue 2 (Temperature Units): REAL METADATA MISMATCH CONFIRMED — arrays are in `°C`, API/UI label them `K`.**
   - `preprocess_yearly.py` converts Kelvin to Celsius (`- 273.15`) and writes NetCDF `units = "degree_Celsius"`. `multi_year_clustering.py` aggregates those NetCDF arrays directly into `physical_composites_*.npz` with no unit conversion (temperature values span `-35.03` to `+41.48 °C`).
   - `backend/app/core/config.py` (`VARIABLE_UNITS`) and `frontend/src/utils/regimes.js` (`VARIABLE_META`) mistakenly declare `"K"`, and `backend/tests/test_endpoints.py` line `270` asserts `"K"`.
   - `GET /api/regimes/{regime_id}/composites` returns **numerical Celsius values** tagged with `"unit": "K"`, causing the `MapPage` legend to display labels such as `Temperature (Mean) · K` alongside Celsius ranges (e.g., `-26.3` to `36.0`).
   - **No scientific results, PCA scores, or clustering metrics are affected** (features are standardized to unit variance prior to PCA, and temperature anomaly differences have equal step size in `°C` and `K`). Only web-layer unit labels and the unit assertion in `test_endpoints.py` need updating when fixes are authorized.

3. **Issue 3 (Documentation Scope): HISTORICAL PILOT / 10-YEAR DOCS VS. EXECUTED 5-YEAR (2021–2025) SYSTEM.**
   - `README.md` and `docs/` (`architecture.md`, `methodology.md`, `workflow.md`) reflect the initial 2024 pilot and planned 2015–2024 10-year roadmap, whereas the executed multi-year research pipeline and web platform operate on the verified **5-year 2021–2025 archive (`1,826` days)**.

---

## Issue 1 — Spatial Latitude Weighting

### 1.1 Exact Source Code Locations & Expressions

| File | Lines | Exact Code / Operation |
|---|---|---|
| `weather_regimes/features/feature_matrix.py` | `68–80` | `compute_spatial_weights(latitudes)`: `lat_rad = np.radians(latitudes)`, `cos_lat = np.clip(np.cos(lat_rad), 0.0, 1.0)`, `weights_1d = np.sqrt(cos_lat)` |
| `weather_regimes/features/feature_matrix.py` | `201–202` | `w_lat_1d = compute_spatial_weights(lats)`; `W_spatial = np.tile(w_lat_1d[:, np.newaxis], (1, n_lon)).astype(target_dtype)` |
| `weather_regimes/features/feature_matrix.py` | `223–245` | Computes Approach A anomalies (`arr - np.mean(arr, axis=0, keepdims=True)`) and Approach B anomalies (`arr[mask] - np.mean(arr[mask], axis=0, keepdims=True)` per calendar month `1..12`) |
| `weather_regimes/features/feature_matrix.py` | `248–274` | `assemble_matrix(anom_dict, approach_name)`: computes `sigma_v = float(np.std(arr_anom))`, `arr_std = arr_anom / sigma_v` (line `261`), then applies weight **once** via `arr_weighted = arr_std * W_spatial[np.newaxis, :, :]` (line `264`), reshapes to `(n_days, n_grid)` (line `267`), and concatenates horizontally to `(n_days, 90750)` (line `272`) |
| `weather_regimes/features/feature_matrix.py` | `276–277` | Calls the identical helper `assemble_matrix` for both Approach A and Approach B |
| `weather_regimes/features/feature_matrix.py` | `290–304` | Saves `X=X_mat`, `w_lat_1d=w_lat_1d`, `scalers=scalers` into compressed `.npz` archives |
| `weather_regimes/clustering/eof_pca.py` | `59–88` | Loads `X_annual`, `X_monthly` directly into `PCA(n_components=n_components, svd_solver=svd_solver, random_state=random_state).fit_transform(X)` with **zero re-weighting** |
| `weather_regimes/clustering/eof_pca.py` | `77–79`, `195` | Reconstructs spatial EOF maps for plotting only by dividing out `W_spatial` (`unweighted = (raw_block / W_spatial_safe) * scalers[var]`) |
| `tests/test_features_and_area_weighting.py` | `11–32` | Explicitly verifies `w_lat = np.sqrt(np.cos(np.radians(lats)))`, `w_lat**2 == cos_lat`, and `w_lat != cos_lat` |

### 1.2 Direct Verification on Saved Feature-Matrix Archives

Inspected both five-year `.npz` archives on `D:\ERA5_Raw_Archive\processed\features\`:

- `feature_matrix_annual_anom_2021_2025.npz`:
  - `lats[0] = 37.00°N`, `lats[-1] = 6.00°N`
  - Saved `w_lat_1d`: `[0.893664, ..., 0.997257]`; `max(|w_lat_1d - np.sqrt(np.cos(np.radians(lats)))|) = 0.00e+00`
  - Saved `X[:, :15125]` (`temperature_mean` block, `float32`) compared against raw 2021–2025 NetCDF anomalies standardized by `sigma_a = 5.473361`:
    - `max(|X_block - (anom / sigma) * sqrt(cos(lat))|) = 0.00e+00`
    - `max(|X_block - (anom / sigma) * cos(lat)|) = 6.08e-01`
- `feature_matrix_monthly_anom_2021_2025.npz`:
  - `w_lat_1d` identical (`max(|w_lat_1d - np.sqrt(np.cos(np.radians(lats)))|) = 0.00e+00`), `scalers['temperature_mean'] = 2.037168`.

### 1.3 Mathematical Distinction (Feature Scaling vs. Squared Distance / Covariance)

- **Transformation applied to stored feature values:** Each standardized anomaly value is multiplied by $w(\phi) = \sqrt{\cos(\phi)}$.
- **Resulting contribution to variance, covariance, and Euclidean distance:** Because PCA covariance $(X^T X)_{jj} / N$ and clustering squared Euclidean distance $d^2(t_1, t_2) = \sum_j (X_{t_1 j} - X_{t_2 j})^2$ square the feature multipliers, $w(\phi)^2 = \left(\sqrt{\cos(\phi)}\right)^2 = \cos(\phi)$ enters **linearly** in proportion to grid-cell surface area ($\mathrm{d}A \propto \cos(\phi)$).
- **Correct documentation wording:** *"Standardized anomalies are weighted once prior to PCA by $\sqrt{\cos(\phi)}$ per grid cell so that cell variance and squared Euclidean clustering distances scale linearly with physical grid-cell area $\cos(\phi)$."*

### 1.4 Impact on Scientific Results

- **None.** Both Approach A and Approach B feature matrices, PCA decompositions, 192 clustering runs, and Phase 9B audit metrics were computed using exact $\sqrt{\cos(\phi)}$ weighting.

---

## Issue 2 — Temperature Units (`°C` vs. `'K'`)

### 2.1 Ground-Truth Units in Preprocessing and Composite Archives

| Layer / File | Lines | Observed Expression / Metadata / Values | Actual Physical Unit |
|---|---|---|---|
| `weather_regimes/preprocessing/preprocess_yearly.py` | `8`, `159–165` | `t2m_slice = ds_main["t2m"].values[mask_main] - 273.15`; `d2m_slice = ... - 273.15` | **`°C`** |
| `weather_regimes/preprocessing/preprocess_yearly.py` | `227–265` | NetCDF variable metadata sets `"units": "degree_Celsius"` for `temperature_mean`, `temperature_min`, `temperature_max`, `dewpoint_mean` | **`°C`** |
| `D:\ERA5_Raw_Archive\processed\era5_india_daily_2024.nc` | — | `attrs["units"] == "degree_Celsius"`; `temperature_mean` in `[-36.26, 43.78]` (mean `20.16`), `temperature_min` in `[-46.53, 36.64]`, `temperature_max` in `[-30.57, 51.60]`, `dewpoint_mean` in `[-46.00, 29.78]` | **`°C`** |
| `weather_regimes/clustering/multi_year_clustering.py` | `527–534`, `555–578` | Streams `era5_india_daily_{2021..2025}.nc` directly with no temperature conversion; computes `abs_{v}`, `mean_{v}`, `anom_{v} = abs - mean` for `10` variables (`dewpoint_mean` omitted) | **`°C`** |
| `weather_regimes/clustering/multi_year_clustering.py` | `605–607` | Figure 5 colorbar explicitly sets `label="°C"` for `temperature_mean` | **`°C`** |
| `physical_composites_Approach_A_KMeans_K4.npz` | — | `abs_temperature_mean`: `[-26.27, 36.03]` (5-yr mean `19.87`), `anom_temperature_mean`: `[-14.90, 13.06]`; `abs_temperature_min`: `[-35.03, 30.86]`, `anom_temperature_min`: `[-15.78, 14.58]`; `abs_temperature_max`: `[-22.85, 41.48]`, `anom_temperature_max`: `[-14.28, 13.55]` | **`°C`** |
| `reports/phase9b_independent_scientific_audit.md` | `192` | Explicitly documents Surface Temperature (`T_mean, T_min, T_max`) unit as `°C` | **`°C`** |

### 2.2 Backend & API Unit Behavior

| File | Lines | Behavior Observed |
|---|---|---|
| `backend/app/core/config.py` | `105–109` | `VARIABLE_UNITS` defines `"temperature_mean": "K"`, `"temperature_min": "K"`, `"temperature_max": "K"`, `"dewpoint_mean": "K"` (**incorrect label**). |
| `backend/app/core/data_loader.py` | `258–281` | `get_composite_data()` loads `.npz` arrays directly via `np.load(...)` without converting temperatures. |
| `backend/app/routers/composites.py` | `72–88` | Populates `CompositeVariableData(absolute=_sanitize_array(abs_arr[regime_id]), anomaly=_sanitize_array(anom_arr[regime_id]), unit=VARIABLE_UNITS.get(var_name, ""))`. Returns **raw Celsius arrays paired with `"unit": "K"`**. |
| `backend/app/routers/daily.py` | `9` | Imports `VARIABLE_UNITS, FEATURES_DAILY` on line 9, but `DailyResponse` (`lines 45–52`) does not include units or physical field values. |
| `backend/app/schemas/responses.py` | `133–137` | `CompositeVariableData` enforces `unit: str` with no unit-value validation. |
| `backend/tests/test_endpoints.py` | `268–272` | `test_composite_has_units` explicitly asserts `assert data["variables"]["temperature_mean"]["unit"] == "K"` on line `270`. |

### 2.3 Frontend Impact Analysis

| File | Lines | Impact Observed |
|---|---|---|
| `frontend/src/utils/regimes.js` | `59–63` | `VARIABLE_META` defines `unit: 'K'` for `temperature_mean`, `temperature_min`, `temperature_max` (not directly rendered, since `MapPage` reads `unit` from the API, but inconsistent in shared metadata). |
| `frontend/src/pages/MapPage.jsx` | `108–133`, `149–155`, `240–303` | `unit = composite?.variables?.[selectedVar]?.unit ?? ''` (line `150`). `ColorLegend` (lines `116–129`) displays `Temperature (Mean) · K` (or `Min`/`Max`) alongside raw Celsius extrema (`-26.3` to `36.0` in **Absolute** mode; `-14.9` to `13.1` in **Anomaly** mode). Canvas rendering (`tempToColor`, `anomalyToColor`, lines `13–53`) normalizes over `[vmin, vmax]` dynamically and has no numeric distortion; `hoveredCell` (`line 141`) is unused (no hover tooltip exists). Published static figure `05_composites_Approach_A_KMeans_K4.png` (`line 345`) correctly displays `°C`. |
| Other 5 pages (`Dashboard`, `Explorer`, `Analytics`, `Transitions`, `Performance`) | — | Do not display composite temperature values or `VARIABLE_META` temperature units. Unaffected. |

### 2.4 Affected Surface & Recommended Corrections

- **Affected Endpoint:** `GET /api/regimes/{regime_id}/composites` (for `temperature_mean`, `temperature_min`, `temperature_max`).
- **Affected Page & Component:** Interactive Weather Map (`MapPage.jsx`) → `ColorLegend` (`line 117`) when viewing `Temperature (Mean)`, `Temperature (Min)`, or `Temperature (Max)` in either `Absolute` or `Anomaly` display mode.
- **Recommended Code Corrections (when edits are approved):**
  1. Change `"K"` to `"°C"` for `temperature_mean`, `temperature_min`, `temperature_max`, and `dewpoint_mean` in [backend/app/core/config.py](file:///C:/Users/kodavalisravya/OneDrive/Desktop/U.S.L/Weather_Regime_Discovery/backend/app/core/config.py#L105-L109) and [frontend/src/utils/regimes.js](file:///C:/Users/kodavalisravya/OneDrive/Desktop/U.S.L/Weather_Regime_Discovery/frontend/src/utils/regimes.js#L59-L63).
  2. Update assertion on line `270` of [backend/tests/test_endpoints.py](file:///C:/Users/kodavalisravya/OneDrive/Desktop/U.S.L/Weather_Regime_Discovery/backend/tests/test_endpoints.py#L270) from `"K"` to `"°C"`.
  3. Update Phase 10B/10C/10D notes if desired, and state `°C` accurately in Phase 11B final documentation while noting `°C` arrays are served directly without conversion.
- **Impact on Scientific Results:** None. All scientific outputs, NetCDFs, composites, standardized feature matrices, PCA variance ratios, and clustering scores are valid and already computed in consistent physical units.

---

## Issue 3 — Documentation Scope (`README.md` and `docs/`)

### 3.1 Inventory of Historical Pilot vs. 10-Year Plan vs. 5-Year Execution Statements

| File | Line(s) | Statement / Content | Horizon Referenced |
|---|---|---|---|
| `README.md` | `7` | `"Study Horizon: 10 Continuous Years (2015–2024 inclusive)"` | 10-year plan (2015–2024) |
| `README.md` | `23` | `"across the 2015–2024 decadal study"` | 10-year plan (2015–2024) |
| `README.md` | `55, 79, 95–105` | Lists 2024 pilot local files (`data/processed/era5_india_daily_2024.nc`, `feature_matrix_*.npz`, `models/pca_models_and_scores.pkl`, `outputs/regime_discovery/`) | 2024 single-year pilot |
| `README.md` | `112` | `"project_status/ # Authoritative 10-year download manifest & storage reports"` | 10-year plan |
| `README.md` | `217–229` | Section 6 (`Pilot Findings & Scientific Compromises (2024 Pilot)`): quotes pilot EOF1 `56.17%`, 5 PCs (`75.08%`), Silhouette `0.4137`, ARI `0.5878`, and refers to `"2015–2024 decadal archive"` expansion | 2024 pilot & 10-year plan |
| `docs/architecture.md` | `27–28, 54–63` | Diagram shows `2023` & `2024` files on `D:`, local 2024 `.npz`/`.pkl` on `C:`, `"10-year tracking"` | 2023–2024 + 10-year plan |
| `docs/architecture.md` | `88` | Mentions `preprocess_2024.py` legacy reference | 2024 pilot |
| `docs/methodology.md` | `94, 106–120` | Formulates SVD and North's Rule for `N = 366` days (`N_eff ≈ 122`), quotes 2024 pilot cutoffs (`5, 9, 15` PCs for A; `28, 39` for B) | 2024 pilot |
| `docs/methodology.md` | `151–162` | Section 6 (`K=4 as an Operational Pilot Compromise`): quotes Silhouette `0.4137` and future `"10-year dataset (2015–2024)"` reassessment | 2024 pilot & 10-year plan |
| `docs/workflow.md` | `53–83`, `125` | Section 3 (`The 10-Year Historical Acquisition Plan (2015–2024)`): lists 2023–2024 complete and 2015–2022 pending | 10-year plan (2015–2024) |
| `docs/workflow.md` | `153–162` | `Scientific Reproduction Checklist` reproduces 2024 pilot outputs (`era5_india_daily_2024.nc`, `reports/clustering/regime_discovery_report.txt`) | 2024 pilot |
| Actual 5-Year System (`D:\ERA5_Raw_Archive\`, `models\*_2021_2025.pkl`, `backend/`, `frontend/`, `reports/phase9b*`, `reports/phase10*`) | — | Five continuous years **`2021–2025`** (`1,826` days), `192` multi-year clustering runs, primary model `Approach A K-Means K=4, 12 PCs` (`EOF1 = 54.90%`, `80.28%` var, Silhouette `0.3310`, ARI `0.5937`, mean persistence `95.08%`, counts `[232, 716, 537, 341]`), plus FastAPI + React/Vite web platform | **Executed 5-year system (2021–2025)** |

### 3.2 Recommended Structure for Distinguishing Scopes in Final Technical Documentation

1. **Clearly separate three chronological stages** in all Phase 11B deliverables (and any subsequent `README.md`/`docs/` updates if approved):
   - **Stage I — Historical 2024 Single-Year Pilot (`366` days):** Prototyping stage (`data/processed/`, `models/pca_models_and_scores.pkl`, `outputs/regime_discovery/`), where `K=4` (`5 PCs`, `Silhouette = 0.4137`) was tested on 1 year.
   - **Stage II — Planned Decadal Roadmap (`2015–2024`):** Architectural acquisition design recorded in `docs/workflow.md` and `download_manifest.json` (`10-year` target horizon).
   - **Stage III — Executed & Audited Production Research System (`2021–2025`, `1,826` days):** The operational five-year ERA5 archive on `D:\ERA5_Raw_Archive\`, five-year PCA (`75` components), `192`-model clustering grid, Phase 9B audited primary model (`Approach A, K-Means, K=4, 12 PCs`, `Silhouette = 0.3310`, `ARI = 0.5937`), and FastAPI + React/Vite web application (`backend/`, `frontend/`).
2. **Never blend pilot numbers (`56.17%`, `5 PCs`, `0.4137`) with 5-year audited numbers (`54.90%`, `12 PCs`, `0.3310`)**: Always label which dataset/period each table or metric belongs to.
3. **Update/annotate `README.md` and `docs/` only after explicit approval**, adding an explicit top-level scope banner or section documenting the 2021–2025 five-year pipeline and Phases 10A–10D full-stack architecture while marking Sections 6 of `README.md`/`methodology.md` and Section 3 of `workflow.md` as historical 2024-pilot / planned-decadal design context.
