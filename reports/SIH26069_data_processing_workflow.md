# SIH26069 — Data Processing Workflow

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Executed Dataset:** Five-year ERA5 reanalysis (`2021-01-01` to `2025-12-31`, `1,826` days, `125 × 121` rectangular domain)  

---

## 1. End-to-End Scientific Workflow Overview

The scientific data processing workflow is executed as a **sequence of modular, standalone CLI stages** (canonical package entrypoints `python -m weather_regimes.<stage>` and compatible wrappers in `src/`), rather than a single monolithic automated pipeline script. Intermediate persisted artifacts decouple expensive upstream stages (GRIB download, NetCDF aggregation, `90,750`-feature matrix construction) from fast downstream PCA, clustering, and web serving.

```mermaid
flowchart TD
    S1["1. check_storage.py & download_era5.py\n(CDS API -> D:\\ERA5_Raw_Archive\\*.grib)"]
    S2["2. inspect_data.py & verify_grib.py\n(GRIB groups, 24h steps, valid_time check)"]
    S3["3. preprocess_yearly.py (--year 2021..2025)\nHourly GRIB -> 11 daily vars in NetCDF4 (-273.15 C, RH, tp*1000)"]
    S4["4. validate_yearly.py\n(8-point bounds, Jensen wind, GRIB tp spot-check)"]
    S5["5. feature_matrix.py (--years 2021-2025)\nlog1p(tp), collin. pruning -> App A & App B anoms -> /sigma_v -> *sqrt(cos(lat)) once"]
    S6["6. eof_pca.py\nRandomized SVD PCA (75 PCs, seed=42)"]
    S7["7. multi_year_clustering.py (cluster_multi_year.py)\n192 configs (2x4x4x6, N=1826) -> CSVs, PKL, Figures, 4 Composite NPZs"]
    S8["8. FastAPI Backend (DataCache)\nReads CSVs, PCA PKL, lazy Composite NPZs, PNGs"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6 --> S7 --> S8
```

---

## 2. Stage-by-Stage Processing Details

### Stage 1: ERA5 Data Acquisition and Archive (`weather_regimes.ingestion.download_era5`, `check_storage`)
- `check_storage.py` checks disk capacity on `D:` against safety margins before downloading.
- `download_era5.py` fetches hourly `reanalysis-era5-single-levels` GRIB data (`[37, 68, 6, 98]` `[N, W, S, E]`) for seven raw variables (`t2m`, `d2m`, `tp`, `u10`, `v10`, `msl`, `tcc`) via `cdsapi` (`0.7.7`) with retry handling, storing `era5_india_hourly_{year}.grib` (`~1.86–1.87 GB/year`) on `D:\ERA5_Raw_Archive\`.

### Stage 2: GRIB Validation and Integrity Checks (`weather_regimes.ingestion.inspect_data`, `verify_grib`)
- `verify_grib.py` (`run_scientific_diagnostics()`) opens GRIB message groups via `cfgrib`, verifies separation of instantaneous (`t2m`, etc.) and forecast-step precipitation (`tp`) groups, flattens 2D `(n_runs, n_steps)` `tp["valid_time"]`, asserts exact `8,760` (`8,784` in leap `2024`) unique timestamps and `24` intervals per UTC day, and checks for NaN/Inf values.

### Stage 3 & 4: Hourly-to-Daily NetCDF Preprocessing & Derived Variables (`weather_regimes.preprocessing.preprocess_yearly`)
- `preprocess_single_year(year)` reads hourly GRIB groups for `2021` through `2025` and aggregates each `24`-hour UTC calendar day into **eleven derived variables** written as `float32` into `D:\ERA5_Raw_Archive\processed\era5_india_daily_{year}.nc`:
  - `temperature_mean`, `temperature_min`, `temperature_max`, `dewpoint_mean` (`°C`, via `- 273.15`, `units: "degree_Celsius"`).
  - `relative_humidity_mean` (`%`, hourly August–Roche–Magnus formula with $a=17.67, b=243.5$, clamped `[0, 100]`, then averaged).
  - `precipitation_total_mm` (`mm/day`, 24-hour sum of `tp * 1000.0`).
  - `wind_speed_mean` (mean of hourly $\sqrt{u_{10}^2 + v_{10}^2}$), `wind_u_mean`, `wind_v_mean` (`m/s`).
  - `mean_sea_level_pressure_hpa` (`hPa`, `msl / 100.0`), `cloud_cover_mean` (`[0, 1]`).
  *(Legacy `preprocess_2024.py` exists for the historical 2024 pilot; `era5_india_daily_2024.nc` is also mirrored in `data/processed/` on `C:`.)*

### Stage 5: Quality-Control Validation (`weather_regimes.preprocessing.validate_yearly`)
- `validate_yearly_netcdf()` and `compare_two_years()` independently verify: exact day count (`365` / `366`), `125 × 121` coordinate alignment, zero NaN/Inf across all `11` variables, $T_{\min} \le T_{\text{mean}} \le T_{\max}$, Jensen's inequality ($\overline{ws} \ge \sqrt{\overline{u}^2 + \overline{v}^2} - 10^{-4}$), physical bounds (`tp >= 0`, `0 <= rh <= 100`, `0 <= tcc <= 1`, `950 <= msl <= 1060 hPa`), and raw GRIB `24`h precipitation spot-checks (`max diff < 1e-3 mm`).

### Stages 6–9: Feature Matrix Generation, Anomalies, Standardisation, and Spatial Weighting (`weather_regimes.features.feature_matrix`)
Implemented cleanly in `prepare_feature_matrices(years=[2021..2025])`:
1. **Collinearity Pruning & Selection:** `evaluate_temperature_redundancy()` confirms `temperature_mean`, `min`, `max` collinearity ($r > 0.992$), retaining six `CORE_VARS` (`temperature_mean`, `relative_humidity_mean`, `precipitation_total_mm`, `wind_u_mean`, `wind_v_mean`, `mean_sea_level_pressure_hpa`).
2. **Precipitation Transform:** Applies `np.log1p(arr, out=arr)` ($\ln(1 + P)$) to `precipitation_total_mm`.
3. **Anomaly Computation:**
   - **Approach A (`annual`):** Subtracts 5-year temporal mean per grid cell (`arr - np.mean(arr, axis=0, keepdims=True)`).
   - **Approach B (`monthly`):** Subtracts 5-year calendar-month mean per grid cell for months `1..12` (`arr[mask] - month_mean`).
4. **Domain-Wide Standardisation (`assemble_matrix`):** Divides each anomaly block by its scalar space-time standard deviation `sigma_v = float(np.std(arr_anom))` (`scalers` dict saved in `.npz`).
5. **Single Application of Spatial Amplitude Weighting:** Computes `w_lat_1d = np.sqrt(np.clip(np.cos(np.radians(latitudes)), 0.0, 1.0))`, broadcasts to `W_spatial`, and multiplies standardized anomalies **once** (`arr_weighted = arr_std * W_spatial[np.newaxis, :, :]`). Feature amplitudes scale by $\sqrt{\cos(\phi)}$ (verified bitwise in Phase 11A.1), so variance and squared Euclidean distance scale linearly by $\cos(\phi)$.
6. **Concatenation & Persistence:** Reshapes each block to `(1826, 15125)` and concatenates into `X` (`1826 × 90750`, `float32`) saved with `--overwrite` protection to `D:\ERA5_Raw_Archive\processed\features\`.

### Stage 10: PCA and Score Generation (`weather_regimes.clustering.eof_pca`)
- `run_pca_decomposition()` loads `feature_matrix_annual_anom_2021_2025.npz` and `feature_matrix_monthly_anom_2021_2025.npz`, applies **no** further spatial weighting, and fits `PCA(n_components=75, svd_solver="randomized", random_state=42)` on each matrix.
- Computes variance cutoffs (`Approach A`: `8 / 12 / 21` PCs for `75% / 80.28% / 85%`, `EOF1 = 54.90%`; `Approach B`: `36 / 53 / 75` PCs for `75% / 80.14% / 84.12%`, `EOF1 = 16.68%`), generates scree/EOF figures (unweighting eigenvectors via `/ W_spatial_safe` for visualization only), and writes `models/pca_models_and_scores_2021_2025.pkl` (`53.7 MB`).

### Stages 11–14: 192-Configuration Clustering, Model Selection, Transition Analysis & Composites (`weather_regimes.clustering.multi_year_clustering`)
Executed via `python -m weather_regimes.clustering.multi_year_clustering` (or wrapper `src/cluster_multi_year.py`, supporting `--skip-composites`):
1. **192-Model Grid Search:** Sweeps `2` approaches × `4` PC subsets × `4` algorithms (`K-Means`, `GMM_diag`, `GMM_full`, `Agglomerative_Ward`) × `K=3..8` on all `1,826` days (`random_state=42`), logging `192/192` `"OK"` runs to `multi_year_clustering_metrics_summary.csv` and fitted estimators to `all_fitted_clustering_models_2021_2025.pkl`.
2. **Primary Selection & Assignments:** Saves daily assignments across `36` `80%`-variance candidate columns (`cluster_assignments_2021_2025.csv`). Independent audit (Phase 9B) validated `Approach_A_80pct_12_PCs_K-Means_K4` (`appA_K-Means_k4`, Silhouette `0.3310`, ARI `0.5937`, `[232, 716, 537, 341]` days, `95.08%` mean persistence, `0` Winter $\leftrightarrow$ SW Monsoon transitions) over $K=3$ (which merges Winter and Post-Monsoon).
3. **Physical Composite Generation:** Unless `--skip-composites` is passed, streams `era5_india_daily_{2021..2025}.nc` to compute cluster means (`abs_`), 5-year grand means (`mean_`), and composite anomalies (`anom_`) across `10` physical variables (`temperature_*` in `°C`) for `4` target models (`Approach_A_KMeans_K4`, `Approach_A_Ward_K4`, `Approach_A_KMeans_K5`, `Approach_B_KMeans_K4`), writing `.npz` archives and `01..05*.png` diagnostic figures.

### Stage 15: Backend Artifact Consumption (`backend/app/core/data_loader.py`)
- FastAPI `DataCache` reads **only** `cluster_assignments_2021_2025.csv`, `multi_year_clustering_metrics_summary.csv`, `pca_models_and_scores_2021_2025.pkl` at startup, `physical_composites_*.npz` lazily on request, and `.png` figures statically—completely decoupling the web application from raw GRIBs, NetCDFs, and `1.16 GB` feature matrices.
- **Known Downstream Metadata Mismatch:** Composite temperature arrays loaded from `physical_composites_*.npz` store values in degrees Celsius (`°C`), whereas the current FastAPI (`backend/app/core/config.py`) and React (`frontend/src/utils/regimes.js`) metadata labels misreport `temperature_*` units as `"K"`.

---

## 3. Input/Output Artifact Ledger & Computational Decoupling

| Stage | Primary Inputs | Persisted Outputs (Verified Paths) | Runtime Cost & Downstream Decoupling |
|---|---|---|---|
| **1–2. Ingestion** | Copernicus CDS (`reanalysis-era5-single-levels`) | `D:\ERA5_Raw_Archive\era5_india_hourly_{2021..2025}.grib` | Slow network I/O (`~9.3 GB` total). Re-run only if raw GRIB missing. |
| **3–5. Preprocessing & QC** | Hourly `.grib` (`D:`) | `D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc` (`~697 MB` total) | High CPU/I/O per year; once created, `.grib` files are no longer needed downstream. |
| **6–9. Feature Engineering** | 5 yearly `.nc` (`D:`) | `D:\ERA5_Raw_Archive\processed\features\feature_matrix_{annual,monthly}_anom_2021_2025.npz` (`~1.16 GB` total) | Memory-intensive (`90,750`-wide `float32`); decouples raw NetCDFs from PCA. |
| **10. EOF / PCA** | Feature `.npz` files (`D:`) | `models/pca_models_and_scores_2021_2025.pkl` (`53.7 MB`) + `reports/pca_2021_2025/*` | Randomized SVD (`75` PCs); once saved, `1.16 GB` `.npz` matrices are not needed for clustering or API serving. |
| **11–14. Clustering & Composites** | `models/pca_models_and_scores_2021_2025.pkl` + `.nc` (for composites) | `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\` (`assignments/`, `metrics/`, `models/`, `composites/`, `figures/`) | Logged runtime `344.8 s` (`5.75 min` full run); `--skip-composites` skips NetCDF streaming to run metrics/models in seconds from PCA scores alone. |
| **15. Web API & UI** | `assignments CSV`, `metrics CSV`, `pca PKL`, lazy `composites NPZ`, `.png` | REST JSON + PNG responses (`backend/` → `frontend/`) | Startup `~1 s`, `~55–73 MB` RAM; zero heavy pipeline recomputation at runtime. |
