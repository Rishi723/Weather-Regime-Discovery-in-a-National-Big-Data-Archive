# SIH26069 — Data Provenance and Lineage

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Authoritative Dataset Horizon:** `2021-01-01` to `2025-12-31` (`1,826` days)  

---

## 1. Source Identity & Reanalysis Status

- **Dataset:** ECMWF **ERA5 Hourly Data on Single Levels** (`reanalysis-era5-single-levels`) via Copernicus Climate Data Store (CDS).
- **Reanalysis Status:** ERA5 is a model–data synthesis produced by the ECMWF Integrated Forecasting System (`IFS Cy41r2`, 4D-Var assimilation), **not** raw weather station observations. Grid cells reflect spatial averages over `0.25° × 0.25°` (`~28 km × 28 km`).
- **Temporal Coverage (Final System):** `2021-01-01` through `2025-12-31` (**`1,826` UTC calendar days**; `2024` has `366` days).
- **Historical Context Distinction:**
  - `2024` single-year pilot artifacts (`data/processed/*`, `models/pca_models_and_scores.pkl`, `outputs/regime_discovery/`) are preserved as historical baseline context only—not the final five-year artifact set.
  - The earlier `2015–2024` 10-year horizon was a planning target documented in `docs/workflow.md` and `download_manifest.json` (`2015–2020` remain marked `"pending"`), not an executed analysis.
- **Geographic Extraction:** Rectangular bounding box `[North=37.0°, West=68.0°, South=6.0°, East=98.0°]` (`125 × 121 = 15,125` grid cells). This is a rectangular grid, **not** an India political boundary or land-only mask.

---

## 2. End-to-End Data Lineage Diagram

```mermaid
flowchart TD
    CDS["Copernicus CDS API\n(reanalysis-era5-single-levels, 0.25 deg hourly)"]
    GRIB["D:\\ERA5_Raw_Archive\\\nera5_india_hourly_2021..2025.grib\n(7 raw vars, ~1.86-1.87 GB/yr)"]
    NC["D:\\ERA5_Raw_Archive\\processed\\\nera5_india_daily_2021..2025.nc\n(1,826 total days x 125x121 x 11 daily vars, C)"]
    FMA["D:\\ERA5_Raw_Archive\\processed\\features\\\nfeature_matrix_annual_anom_2021_2025.npz\n(Approach A: 1,826 x 90,750 float32)"]
    FMB["D:\\ERA5_Raw_Archive\\processed\\features\\\nfeature_matrix_monthly_anom_2021_2025.npz\n(Approach B: 1,826 x 90,750 float32)"]
    PCA["<PROJECT_ROOT>/models/\npca_models_and_scores_2021_2025.pkl\n(75 PCs each, scores 1,826 x 75)"]
    CLUST["D:\\ERA5_Raw_Archive\\processed\\clustering_2021_2025\\\nmetrics (192x25 CSV), models (PKL),\nassignments (1,826x40 CSV), figures (PNG)"]
    COMP["D:\\ERA5_Raw_Archive\\processed\\clustering_2021_2025\\composites\\\n4 physical_composites_*.npz\n(10 vars, 125x121, temp in deg C)"]
    APP["Backend FastAPI (DataCache)\n& Frontend React/Vite SPA"]

    CDS -->|download_era5.py| GRIB
    GRIB -->|preprocess_yearly.py\n-273.15 C, ARM RH, tp*1000| NC
    NC -->|feature_matrix.py\nlog1p(tp), collin. pruning,\nApp A & B anoms, /sigma_v,\n*sqrt(cos(lat)) once| FMA
    NC -->|feature_matrix.py| FMB
    FMA -->|eof_pca.py\nRandomized SVD| PCA
    FMB -->|eof_pca.py\nRandomized SVD| PCA
    PCA -->|multi_year_clustering.py\n192 models, seed=42| CLUST
    NC -->|multi_year_clustering.py\nregime means & anomalies| COMP
    CLUST -->|assignment labels| COMP
    PCA -->|startup RAM| APP
    CLUST -->|startup CSV & static PNG| APP
    COMP -->|lazy load NPZ| APP
```

---

## 3. Raw & Derived Variable Transformations

### 3.1 Seven Raw ERA5 Variables (`GRIB` on `D:`)
- `t2m` (`K`) — 2 m air temperature
- `d2m` (`K`) — 2 m dewpoint temperature
- `tp` (`m`) — 1-hour forecast-step precipitation accumulation
- `u10` (`m s**-1`) — 10 m eastward wind
- `v10` (`m s**-1`) — 10 m northward wind
- `msl` (`Pa`) — mean sea-level pressure
- `tcc` (`[0, 1]`) — total cloud cover

### 3.2 Eleven Derived Daily Variables (`NetCDF` on `D:`, `preprocess_yearly.py`)
1. `temperature_mean` (`degree_Celsius` / `°C`): $\text{mean}_h(T_h - 273.15)$ **[Core]**
2. `temperature_min` (`°C`): $\min_h(T_h - 273.15)$
3. `temperature_max` (`°C`): $\max_h(T_h - 273.15)$
4. `dewpoint_mean` (`°C`): $\text{mean}_h(T_{d,h} - 273.15)$ *(stored in NetCDFs; excluded from composite NPZs)*
5. `relative_humidity_mean` (`%`): mean of hourly clamped August–Roche–Magnus ratio ($a=17.67, b=243.5$) **[Core]**
6. `precipitation_total_mm` (`mm/day`): $\sum_{h=0}^{23} (\text{tp}_h \times 1000.0)$ **[Core, as $\ln(1 + P)$]**
7. `wind_speed_mean` (`m/s`): $\text{mean}_h\sqrt{u_{10,h}^2 + v_{10,h}^2}$
8. `wind_u_mean` (`m/s`): $\text{mean}_h(u_{10,h})$ **[Core]**
9. `wind_v_mean` (`m/s`): $\text{mean}_h(v_{10,h})$ **[Core]**
10. `mean_sea_level_pressure_hpa` (`hPa`): $\text{mean}_h(\text{msl}_h / 100.0)$ **[Core]**
11. `cloud_cover_mean` (`[0, 1]`): $\text{mean}_h(\text{tcc}_h)$

### 3.3 Core Predictor Matrix Conditioning (`feature_matrix.py`)
- **Six Core Predictors:** `temperature_mean` (selected after `r > 0.992` temperature collinearity pruning), `relative_humidity_mean`, `log1p(precipitation_total_mm)`, `wind_u_mean`, `wind_v_mean`, `mean_sea_level_pressure_hpa` ($6 \times 15,125 = 90,750$ features).
- **Anomaly Extraction:** Approach A subtracts 5-year temporal grand mean per cell; Approach B subtracts 5-year monthly mean per cell and month (`1..12`).
- **Standardisation & Weighting:** Each variable block is divided by domain-wide $\sigma_v$ (`scalers`) and multiplied **once** before PCA by `w_lat_1d = sqrt(clip(cos(radians(latitudes)), 0, 1))`, producing **`1,826 × 90,750` `float32`** matrices in both `.npz` files.

---

## 4. Artifact Provenance & Verification Table

| Artifact Name | Source / Input | Transformation Applied | Output Location | Verification Status (Phases 9B–11A.1) |
|---|---|---|---|---|
| **Raw Hourly GRIBs (`2021–2025`)** | CDS API (`reanalysis-era5-single-levels`) | Direct yearly GRIB download | `D:\ERA5_Raw_Archive\era5_india_hourly_{2021..2025}.grib` | File sizes verified (`~1.86–1.87 GB`/yr); **raw internal GRIB checksums & manifest SHA-256 not re-hashed in Phases 11A–11C**. |
| **Daily NetCDFs (`2021–2025`)** | Hourly GRIBs (`2021–2025`) | `preprocess_yearly.py`: 24h UTC aggregation, `-273.15` °C, ARM RH, `tp*1000`, `msl/100` | `D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc` | **Directly verified:** `1,826` days (`365/366`), `125×121`, `11` vars, `units: degree_Celsius`. |
| **Feature Matrix A (Grand Mean)** | 5 Daily NetCDFs (`2021–2025`) | `feature_matrix.py`: `log1p(tp)`, 5-yr grand-mean anom, `/sigma_v`, `*sqrt(cos(lat))` once | `D:\ERA5_Raw_Archive\processed\features\feature_matrix_annual_anom_2021_2025.npz` | **Directly verified:** `(1826, 90750) float32`, `603.3 MB`; `w_lat` & `X` bitwise diff `0.00e+00`. |
| **Feature Matrix B (Monthly Clim.)** | 5 Daily NetCDFs (`2021–2025`) | `feature_matrix.py`: `log1p(tp)`, 5-yr monthly-mean anom, `/sigma_v`, `*sqrt(cos(lat))` once | `D:\ERA5_Raw_Archive\processed\features\feature_matrix_monthly_anom_2021_2025.npz` | **Directly verified:** `(1826, 90750) float32`, `609.4 MB`; `w_lat` diff `0.00e+00`. |
| **PCA Models & Scores Archive** | Feature Matrices A & B | `eof_pca.py`: Randomized SVD (`75` PCs, `random_state=42`), no extra spatial weighting | `<PROJECT_ROOT>/models/pca_models_and_scores_2021_2025.pkl` (`53.7 MB`) | **Directly verified:** `scores_annual`/`scores_monthly` `(1826, 75)`, EOF1 A `54.90%` (`80.28%` at 12 PCs), B `16.68%` (`80.14%` at 53 PCs, `84.12%` at 75). |
| **PCA Scree, EOF Maps & Top-20 CSVs** | `pca_models_and_scores_2021_2025.pkl` | Eigenvalue variance & unweighted loading plots | `<PROJECT_ROOT>/reports/pca_2021_2025/` (`3` PNG, `2` CSV) + `reports/pca_report_2021_2025.txt` | Presence & PNG HTTP `200` serving verified (`01` scree PNG). |
| **192-Experiment Metrics & Models** | `pca_models_and_scores_2021_2025.pkl` | `multi_year_clustering.py`: 2×4×4×6 grid (`N=1,826`, seed `42`) | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv` & `models\all_fitted_clustering_models_2021_2025.pkl` | Row count (`192`), `192/192` `"OK"`, audited K=3/K=4/Ward K=4/App B K=4 & Top-10 checked; **not every individual row inspected**. |
| **Daily Regime Assignments CSV** | `all_fitted_clustering_models_2021_2025.pkl` | Exported `36` 80%-var model columns + dates/seasons | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\assignments\cluster_assignments_2021_2025.csv` | **Directly verified:** `(1826, 40)`, `0` NaNs, `[232, 716, 537, 341]`, Phase 9B transition/yearly checks. |
| **Physical Composite NPZs (`4` files)** | 5 Daily NetCDFs + `assignments_dict` | Conditional regime means (`abs_`), 5-yr grand mean (`mean_`), anomalies (`anom_`) over `10` vars | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\composites\physical_composites_{Approach_A_KMeans_K4,Approach_A_KMeans_K5,Approach_A_Ward_K4,Approach_B_KMeans_K4}.npz` | Key structure (`35` keys, `10` vars) verified across all `4`; **explicit temp bounds (`°C`) verified on `Approach_A_KMeans_K4`**. |
| **Clustering Diagnostic PNGs (`8` files)** | Metrics CSV, assignments, composites | `matplotlib`/`seaborn` plots (`01`–`05_*.png`) | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\figures\` | Verified on disk; `4` figures served `200 OK` through API/UI. |
| **Web Application Consumption** | Startup CSVs + PCA PKL + lazy NPZs + PNGs | FastAPI `DataCache` → Pydantic JSON → Vite proxy → React SPA | `<PROJECT_ROOT>/backend/` & `<PROJECT_ROOT>/frontend/` | Verified via Phase 10D (`PASS WITH LIMITATIONS`). **Open defect: API & frontend label composite temperatures (`°C`) as `"K"`.** |
| **Legacy 2024 Pilot Artifacts** | 2024 single-year GRIB (`366` days) | Early `2024` pilot scripts | `<PROJECT_ROOT>/data/processed/`, `models/pca_models_and_scores.pkl`, `outputs/` | Preserved unmodified as historical context only. |

---

## 5. Checksums, Manifests, and Evidence Limitations

1. **Manifest Ledger (`reports/archive_manifests/download_manifest.json` & `reports/project_status/download_manifest.json`):** Stores raw and processed file paths, sizes, and SHA-256 records for years `2015–2025` (`2021–2025` marked `download_status: "verified"`, `processing_status: "verified"`, `validation_status: "passed"`; `2015–2020` marked `"pending"`). Phases 11A–11E did **not** re-compute SHA-256 digests on the `~9.3 GB` raw GRIB files, so manifest hashes remain historical ingestion records rather than freshly re-hashed Phase 11 digests.
2. **Temperature Unit Metadata Defect (Disclosed Open Bug):** All daily NetCDF and composite temperature arrays contain values in **`°C`**, whereas backend `VARIABLE_UNITS`, frontend `VARIABLE_META`, and `backend/tests/test_endpoints.py:270` currently specify **`"K"`**. Both `/api/regimes/{id}/composites` and the frontend `Interactive Weather Map` legend therefore expose Celsius values under an erroneous `"K"` label until fixed in a future maintenance step.
