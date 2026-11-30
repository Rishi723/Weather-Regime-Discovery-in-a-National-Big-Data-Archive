# SIH26069 — Final Technical Report: Weather Regime Discovery in a National Big Data Archive

**Smart India Hackathon 2026 — Problem ID:** `SIH26069`  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Project Title:** Weather Regime Discovery in a National Big Data Archive  
**Study Period (Executed System):** 2021-01-01 to 2025-12-31 (`1,826` daily samples)  
**Repository Root:** `<PROJECT_ROOT>`  
**Authoritative Archive Root:** `D:\ERA5_Raw_Archive\`  
**Report Date:** 2026-11-29  

---

## 1. Executive Summary

This report documents the end-to-end scientific pipeline, empirical findings, full-stack software architecture, validation evidence, and known limitations of the **SIH26069 Weather Regime Discovery** platform. The executed system ingests and preprocesses five continuous years (`2021-01-01` through `2025-12-31`, `1,826` days) of ECMWF ERA5 hourly single-level reanalysis over a rectangular South Asian domain (`6°N–37°N, 68°E–98°E`, `0.25° × 0.25°`, `125 × 121 = 15,125` grid cells) into daily meteorological state vectors, applies multivariate standardization and latitudinal $\sqrt{\cos(\phi)}$ spatial weighting across six core predictors (`90,750` features/day), projects daily states into orthogonal Empirical Orthogonal Function (EOF/PCA) spaces, and evaluates `192` unsupervised clustering configurations across two anomaly formulations, four algorithms, four PC truncations, and cluster counts $K \in \{3, \dots, 8\}$.

The primary selected classification model—**Approach A (5-year temporal-mean anomalies), K-Means ($K=4$), using `12` Principal Components (`80.28%` explained variance)**—recovers four persistent, physically distinct atmospheric circulation regimes aligned with the South Asian monsoon cycle: **Post-Monsoon** (`232` days, `12.71%`), **Southwest Monsoon** (`716` days, `39.21%`), **Winter** (`537` days, `29.41%`), and **Pre-Monsoon** (`341` days, `18.67%`). Audited quality metrics are **Silhouette = `0.3310`**, **Davies–Bouldin = `1.2488`**, **Calinski–Harabasz = `1389.13`**, **Adjusted Rand Index (vs. IMD 4-season calendar) = `0.5937`**, **NMI = `0.6190`**, **mean daily persistence = `95.08%`**, **overall mean contiguous run duration = `24.68` days**, and **zero (`0`) direct Winter $\leftrightarrow$ Southwest Monsoon transitions** across all `1,825` daily step transitions. A complementary **Approach B** (monthly climatological anomalies, $K=4$, `53` PCs) yields low geometric separation (**Silhouette = `0.0628`**, **ARI = `0.0113`**, **mean duration = `3.60` days**) and is documented strictly as an exploratory partition of continuous sub-monthly synoptic variability rather than a validated discrete regime model.

To make these retrospective research artifacts interactively inspectable, a modular **FastAPI** backend (`backend/`) and **React 19 + Vite 8** frontend (`frontend/`) were implemented and audited in Phase 10D (`PASS WITH LIMITATIONS`: `65/65` backend tests, `48/48` scientific pipeline tests with `26` subtests, passing production build, and zero console/JS/network errors in headless Chrome across all six pages on desktop and mobile viewports). One open application metadata defect discovered during Phase 11A.1—temperature unit labels reported as `"K"` by the backend API and frontend map legend while underlying arrays store `"°C"`—is explicitly disclosed in Section 13.

---

## 2. Problem Statement and Objectives

### 2.1 Motivation (`SIH26069`)
Indian atmospheric circulation is governed by multi-scale phenomena ranging from planetary monsoon wind reversals and continental radiative cooling to sub-monthly synoptic depressions and Western Disturbances. Conventional meteorological classification relies on fixed calendar month boundaries (such as the India Meteorological Department (IMD) four-season schedule: Winter JF, Pre-Monsoon MAM, Southwest Monsoon JJAS, and Post-Monsoon OND), which cannot capture interannual shifts in monsoon onset, withdrawal dates, or circulation transitions directly from physical state fields.

### 2.2 Technical Objectives
1. **Scalable Reanalysis Pipeline:** Process multi-gigabyte hourly ERA5 GRIB archives (`~1.86 GB/year`) into CF-style daily NetCDF datasets stored cleanly on external high-capacity storage (`D:\ERA5_Raw_Archive\`) without duplicating multi-gigabyte binaries onto Drive `C:`.
2. **Physically Consistent Feature Space:** Mitigate thermal collinearity, normalize skewed convective precipitation, standardize heterogeneous physical units, and apply exact latitude-area weighting before dimensionality reduction.
3. **Comparative Unsupervised Regime Discovery:** Compare full seasonal-synoptic anomalies (**Approach A**) against sub-monthly climatological anomalies (**Approach B**) across $K$-Means, diagonal/full-covariance Gaussian Mixture Models (GMM), and Ward Agglomerative clustering.
4. **Independent Scientific Audit:** Verify cluster statistics, transition probabilities, composite physics, and reporting consistency without relying on unverified summaries.
5. **Interactive Research Interface:** Expose verified classifications, spatial composites, transition statistics, PCA spectra, and experiment metrics via a tested FastAPI service and React + Vite web application for retrospective scientific exploration.

### 2.3 Historical Development Context (Pilot vs. Planned Horizon vs. Final System)
Repository history spans three distinct stages that must not be conflated:

| Development Stage | Time Span & Sample Size | Scope & Status | Key Distinguishing Artifacts / Metrics |
|---|---|---|---|
| **2024 Single-Year Pilot** | `2024-01-01` to `2024-12-31` (`366` days) | Exploratory prototype (retained for regression/backup; **superseded** by 5-year model) | Local `data/processed/*2024*`, `models/pca_models_and_scores.pkl`, `outputs/regime_discovery/`. Pilot Approach A EOF1 = `56.17%`, `5` PCs (`75.08%`), $K=4$ Silhouette = `0.4137`, ARI = `0.5878`. |
| **Earlier 10-Year Plan** | `2015–2024` (10 years) | **Planning blueprint only** documented in earlier [README.md](../README.md) and [workflow.md](../docs/workflow.md); **not completed** | `reports/project_status/download_manifest.json`, `docs/workflow.md` Section 3. |
| **Executed 5-Year Final System (This Report)** | **`2021-01-01` to `2025-12-31` (`1,826` days)** | **Completed, independently audited (Phase 9B), and deployed in web platform (Phases 10A–10D)** | `D:\ERA5_Raw_Archive\processed\`, `models\pca_models_and_scores_2021_2025.pkl`, `backend/`, `frontend/`. Approach A EOF1 = `54.90%`, `12` PCs (`80.28%`), $K=4$ Silhouette = `0.3310`, ARI = `0.5937`. |

All primary results, tables, and application views in this report refer strictly to the **completed five-year 2021–2025 system**.

---

## 3. Dataset and Geographic Domain

| Domain / Dataset Attribute | Verified Value | Primary Evidence Source |
|---|---|---|
| **Source Dataset** | ECMWF ERA5 Hourly Reanalysis on Single Levels (`reanalysis-era5-single-levels`) | [download_era5.py](../weather_regimes/ingestion/download_era5.py#L30), [dataset_config.yaml](../configs/dataset_config.yaml) |
| **Executed Period** | `2021-01-01` to `2025-12-31` (5 continuous years) | `era5_india_daily_{2021..2025}.nc`, `cluster_assignments_2021_2025.csv` |
| **Total Daily Samples** | `1,826` days (`365 + 365 + 365 + 366 [2024 leap year] + 365`) | Direct NetCDF inspection & `tests/test_audit_phase9.py` |
| **Spatial Resolution** | `0.25° × 0.25°` regular latitude–longitude grid | [dataset_config.yaml](../configs/dataset_config.yaml#L8-L16) |
| **Geographic Bounding Box** | `6.00°N–37.00°N`, `68.00°E–98.00°E` | Direct NetCDF inspection; [config.py](../backend/app/core/config.py#L67-L76) |
| **Grid Dimensions** | `125` latitude points × `121` longitude points = **`15,125` grid cells** | Direct NetCDF & composite NPZ verification |
| **Domain Geometry** | **Rectangular latitude–longitude bounding box**, not an exact Indian political or land-only mask | Includes Arabian Sea, Bay of Bengal, northern Indian Ocean, Himalayas/Tibetan margin, and neighbouring land areas |

---

## 4. Data Ingestion and Preprocessing

### 4.1 Raw ERA5 Variables and Storage Layout
Five yearly hourly GRIB archives (`era5_india_hourly_{2021..2025}.grib`, `~1.86–1.87 GB` each, plus `.idx` sidecars) are stored on `D:\ERA5_Raw_Archive\`. Each archive contains seven raw ECMWF surface variables:

1. `t2m` — 2 m air temperature ($\text{K}$)
2. `d2m` — 2 m dewpoint temperature ($\text{K}$)
3. `tp` — Total precipitation ($\text{m}$ per 1-hour forecast accumulation step)
4. `u10` — 10 m eastward (zonal) wind component ($\text{m s}^{-1}$)
5. `v10` — 10 m northward (meridional) wind component ($\text{m s}^{-1}$)
6. `msl` — Mean sea-level pressure ($\text{Pa}$)
7. `tcc` — Total cloud cover fraction ($[0, 1]$)

### 4.2 Daily Aggregation & Physical Formulations
[preprocess_yearly.py](../weather_regimes/preprocessing/preprocess_yearly.py) aggregates exactly `24` UTC hourly steps per calendar day (`expected_days * 24` hours verified) into eleven derived daily variables in CF-annotated daily NetCDF4 files (`D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc`, `~145.6–146.5 MB` per year):

| # | Derived Daily Variable | Source | Aggregation & Unit Conversion | Stored NetCDF Unit | Core Predictor? |
|:-:|:---|:---|:---|:---:|:---:|
| 1 | `temperature_mean` | `t2m` | Daily mean of $(T - 273.15)$ | `degree_Celsius` (`°C`) | **Yes** |
| 2 | `temperature_min` | `t2m` | Daily min of $(T - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary |
| 3 | `temperature_max` | `t2m` | Daily max of $(T - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary |
| 4 | `dewpoint_mean` | `d2m` | Daily mean of $(T_d - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary |
| 5 | `relative_humidity_mean` | `t2m`, `d2m` | Mean of hourly August–Roche–Magnus $RH = \text{clip}(100 \cdot e(T_d)/e_s(T), 0, 100)$ ($a=17.67, b=243.5$) | `percent` (`%`) | **Yes** |
| 6 | `precipitation_total_mm` | `tp` | 24-hour sum $\sum_{h=0}^{23} \text{tp}_h \times 1000.0$ | `mm` (`mm/day`) | **Yes** (as $\ln(1+P)$) |
| 7 | `wind_speed_mean` | `u10`, `v10` | Daily mean of hourly $\sqrt{u_{10}^2 + v_{10}^2}$ | `m s**-1` (`m/s`) | Auxiliary |
| 8 | `wind_u_mean` | `u10` | Daily mean $u_{10}$ | `m s**-1` (`m/s`) | **Yes** |
| 9 | `wind_v_mean` | `v10` | Daily mean $v_{10}$ | `m s**-1` (`m/s`) | **Yes** |
| 10 | `mean_sea_level_pressure_hpa` | `msl` | Daily mean of $(\text{msl} / 100.0)$ | `hPa` | **Yes** |
| 11 | `cloud_cover_mean` | `tcc` | Daily mean of `tcc` | `[0, 1]` fraction | Auxiliary |

Pre-allocation with `np.nan` and post-aggregation assertions enforce zero NaNs, thermal ordering ($T_{\min} \le T_{\text{mean}} \le T_{\max}$), non-negative precipitation, clamped humidity ($[0, 100]\%$), cloud cover bounds ($[0, 1]$), and MSLP bounds ($[850, 1060]\text{ hPa}$ in `preprocess_yearly.py`; $[920, 1060]\text{ hPa}$ in [data_dictionary.md](../docs/data_dictionary.md#L98)).

---

## 5. Feature Engineering and Anomaly Approaches

Feature engineering is implemented in [feature_matrix.py](../weather_regimes/features/feature_matrix.py) and saves compressed `float32` feature matrices of shape **`(1826, 90750)`** (`6 core variables × 15,125 grid cells`).

### 5.1 Predictor Selection and Nonlinear Transform
- **Temperature Collinearity Pruning:** Across space-time points, daily `temperature_mean`, `temperature_min`, and `temperature_max` exhibit extreme collinearity ($r > 0.992$ per [pca_report_2021_2025.txt](./pca_report_2021_2025.txt#L20)). Only `temperature_mean` enters the core PCA predictor vector so temperature variance does not triple-count thermal structure relative to dynamic variables (`u`, `v`, `mslp`). `temperature_min`, `temperature_max`, `wind_speed_mean`, and `cloud_cover_mean` remain available for physical composite profiling (`dewpoint_mean` is retained in daily NetCDFs but excluded from composite `target_vars`).
- **Precipitation Skewness Normalization:** Daily precipitation `precipitation_total_mm` is strongly zero-inflated and right-skewed; `np.log1p(arr, out=arr)` ($\tilde{P} = \ln(1 + P)$) is applied prior to anomaly calculation (`feature_matrix.py:210–213`).

### 5.2 Two Anomaly Formulations
1. **Approach A — Five-Year Temporal Grand-Mean Anomaly** (`feature_matrix_annual_anom_2021_2025.npz`, `603,288,813` bytes):
   $$X'_{\text{A}, v}(t, y, x) = X_v(t, y, x) - \frac{1}{1826} \sum_{\tau=1}^{1826} X_v(\tau, y, x)$$
   Retains both the large-scale seasonal cycle (winter–summer thermal contrast and monsoon reversal) and synoptic/interannual departures.
2. **Approach B — Five-Year Monthly Climatological Anomaly** (`feature_matrix_monthly_anom_2021_2025.npz`, `609,378,824` bytes):
   $$X'_{\text{B}, v}(t, y, x) = X_v(t, y, x) - \overline{X}_v(\text{month}(t), y, x)$$
   Subtracts the 5-year mean for each calendar month $m \in \{1, \dots, 12\}$ at every grid point, isolating sub-monthly/intra-seasonal synoptic fluctuations.

### 5.3 Standardization and Exact Spatial Latitude Weighting
Inside `assemble_matrix()` (`feature_matrix.py:248–274`):
1. **Domain-Wide Standardization:** Each variable's anomaly array is divided by its scalar space-time standard deviation $\sigma_v = \text{np.std}(X'_v)$ across all $1,826 \times 15,125$ points (`sigma_v = 5.473361` for `temperature_mean` in Approach A; `2.037168` in Approach B).
2. **Spatial Area Weighting:** Each standardized value is multiplied **once** before PCA (`feature_matrix.py:264`) by the 1D latitude weight broadcast across longitudes:
   $$w(\phi) = \sqrt{\text{clip}(\cos(\phi_{\text{rad}}), 0.0, 1.0)}$$
   (`compute_spatial_weights`, `feature_matrix.py:68–80`). Values range from `0.893664` at `37.00°N` to `0.997257` at `6.00°N`.
3. **Feature Transformation vs. Covariance / Squared Distance:** Because **feature amplitudes** in the stored matrix `X` are multiplied by $\sqrt{\cos(\phi)}$ (verified bitwise in Phase 11A.1 with `max_abs_diff = 0.00e+00`), both the spatial covariance entries $(X^T X)_{jj}/N$ in PCA and squared Euclidean clustering distances $d^2(t_1, t_2) = \sum_j w(\phi_j)^2 (A_{t_1 j} - A_{t_2 j})^2 = \sum_j \cos(\phi_j) (A_{t_1 j} - A_{t_2 j})^2$ weight each grid cell linearly in proportion to physical surface area $\cos(\phi)$. The feature matrix is **never** multiplied directly by $\cos(\phi)$.

---

## 6. PCA and Dimensionality Reduction

Using [eof_pca.py](../weather_regimes/clustering/eof_pca.py), `sklearn.decomposition.PCA` with `n_components=75`, `svd_solver="randomized"`, and `random_state=42` was fit independently on `X_annual` and `X_monthly` without re-weighting (`models/pca_models_and_scores_2021_2025.pkl`, `56,292,875` bytes, score matrices `(1826, 75)`).

| Variance Metric / Cutoff | Approach A (Grand-Mean Anomaly) | Approach B (Monthly Climatological Anomaly) |
|---|---:|---:|
| **Retained PCA Archive Components** | `75` | `75` |
| **EOF1 Explained Variance** | **`54.90%`** (`54.8977%`) | **`16.68%`** (`16.6789%`) |
| **EOF2 Explained Variance** | `8.30%` | `6.69%` |
| **EOF3 / EOF4 Explained Variance** | `4.57%` / `2.17%` | `5.51%` / `5.07%` |
| **Leading 4 Modes Cumulative** | `69.94%` | `33.95%` |
| **Leading 10 Modes Cumulative** | `78.52%` | `52.35%` |
| **~75% Variance Target** | `8` PCs (`76.21%`) | `36` PCs (`75.11%`) |
| **~80% Variance Target (Selected Baseline)** | **`12` PCs (`80.28%`, `80.2753%`)** | **`53` PCs (`80.14%`, `80.1391%`)** |
| **~85% Variance Target** | `21` PCs (`85.14%`) | `75` PCs (`84.12%`, all retained PCs) |

**Retained vs. Clustering Components:** Although `75` PCs (`scores_annual`, `scores_monthly`) are archived for scree diagnostics (`reports/pca_2021_2025/`), clustering uses specific truncated subsets (`12` PCs in the primary Approach A model; `53` PCs in the 80%-variance Approach B reference) to balance variance retention against high-dimensional noise dilution.

---

## 7. Clustering Experiment Design

[multi_year_clustering.py](../weather_regimes/clustering/multi_year_clustering.py) evaluated a complete **`192`-configuration grid** (`2` approaches × `4` PC choices × `4` algorithms × `6` cluster counts) on all `N = 1,826` days (no subsampling), with `random_state=42`:

- **Approaches & PC Truncations:**
  - Approach A: `5` PCs (sensitivity), `8` PCs (~75%), `12` PCs (~80%), `21` PCs (~85%).
  - Approach B: `20` PCs (sensitivity), `36` PCs (~75%), `53` PCs (~80%), `75` PCs (~85%).
- **Algorithms:** `K-Means` (`n_init=20`), `GMM_diag` (`covariance_type="diag", n_init=10`), `GMM_full` (`covariance_type="full", n_init=10, reg_covar=1e-4`), and `Agglomerative_Ward` (`linkage="ward"`).
- **Cluster Counts:** $K \in \{3, 4, 5, 6, 7, 8\}$.
- **Completion Status:** All **`192/192` configurations** completed with `status == "OK"` (archived in `all_fitted_clustering_models_2021_2025.pkl` and `multi_year_clustering_metrics_summary.csv`).

### 7.1 Key Audited Comparison Across Primary Alternatives
Values below are verified from `multi_year_clustering_metrics_summary.csv` and [phase9b_independent_scientific_audit.md](./phase9b_independent_scientific_audit.md):

| Configuration (`Experiment ID`) | PCs | $K$ | Silhouette ↑ | Davies–Bouldin ↓ | Calinski–Harabasz ↑ | Seasonal ARI ↑ | Seasonal NMI ↑ | Mean Persist. | Mean Run (d) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **Approach A · K-Means (`Primary Selected`)** | `12` | **`4`** | **`0.3310`** | **`1.2488`** | **`1389.13`** | **`0.5937`** | **`0.6190`** | **`95.08%`** | **`24.68`** |
| Approach A · K-Means (`K=3`) | `12` | `3` | `0.3485` | `1.1707` | `1768.83` | `0.5213` | `0.5247` | `96.13%` | `28.98` |
| Approach A · Agglomerative Ward (`K=4`) | `12` | `4` | `0.3179` | `1.2947` | `1348.32` | `0.5922` | `0.6320` | `96.25%` | `32.04` |
| Approach A · K-Means (`K=5`) | `12` | `5` | `0.2600` | `1.4872` | `1213.70` | `0.5453` | — | — | `17.2` |
| Approach B · K-Means (`Exploratory`) | `53` | `4` | `0.0628` | `2.9993` | `149.26` | `0.0113` | `0.0105` | — | `3.60` |

### 7.2 Model Selection Rationale ($K=4$ vs. $K=3$, and Approach A vs. Approach B)
1. **Why $K=4$ over $K=3$:** Although $K=3$ achieves slightly higher geometric compactness (`Silhouette 0.3485` vs. `0.3310`, `DB 1.1707` vs. `1.2488`), Phase 9B auditing proved that $K=3$ merges `289` days of Winter (`JF`, `97.6%`) and `323` days of Post-Monsoon (`OND`, `70.2%`) into a single heterogeneous cluster, dropping seasonal ARI from `0.5937` to `0.5213`. Selecting $K=4$ trades a small geometric margin (`-0.0175` Silhouette) to separate dry continental Winter conditions from cyclonically active Post-Monsoon/Northeast Monsoon conditions. $K=4$ is a scientifically justified descriptive choice for macro-scale seasonal-synoptic regimes, not a universally optimal truth or a predictive forecast model.
2. **Approach B Interpretation:** Subtracting monthly climatology removes the planetary seasonal cycle and leaves high-frequency transient synoptic disturbances (active/break spells, monsoon depressions, Western Disturbances). Because those transients form a continuous unimodal spectrum rather than separated phase-space clusters, Approach B ($K=4$, `53` PCs) yields **Silhouette = `0.0628`**, **ARI = `0.0113`**, and **mean duration = `3.60` days**. Approach B is strictly an **exploratory decomposition of high-frequency variability**, not a validated discrete synoptic-regime model.

---

## 8. Selected Four-Regime Classification (`Approach_A_80pct_12_PCs_K-Means_K4`)

Verified counts, percentages, Markov persistence, spell durations, and physical interpretations (`cluster_assignments_2021_2025.csv`, column `appA_K-Means_k4`, and Phase 9B audit):

| Cluster Index (`appA_K-Means_k4`) | Regime Label | Days | Share (`%`) | Daily Persistence ($T_{ii}$) | Mean Duration | Physical & Seasonal Interpretation |
|---:|---|---:|---:|---:|---:|---|
| **`0`** | **Post-Monsoon** | `232` | `12.71%` | `91.81%` | `12.21 d` | Monsoon trough retreat, northwest high buildup, easterly/northeasterly Bay of Bengal flow, peninsular rainfall (`99.6%` of days in OND in Phase 9B audit). |
| **`1`** | **Southwest Monsoon** | `716` | `39.21%` | `98.18%` | `55.08 d` | Active summer monsoon: deep North Indian barometric trough (`-4` to `-7 hPa`, min `-9.24 hPa`), Somali cross-equatorial low-level jet (`12–18 m/s`), cloud/evaporative surface cooling, intense Western Ghats/Northeast/central rainfall (longest spell: `151` consecutive days in 2022). |
| **`2`** | **Winter** | `537` | `29.41%` | `95.90%` | `23.35 d` | Continental anticyclone & positive MSLP ridge (`+4` to `+7 hPa`, max `+11.73 hPa`), negative north/central temperature anomalies (`-3` to `-6 °C`), dry northeasterly outflow (`2–5 m/s`), suppressed continental rainfall. |
| **`3`** | **Pre-Monsoon** | `341` | `18.67%` | `94.43%` | `17.95 d` | Northwestern thermal low (`-3` to `-5 hPa`), strong positive surface temperature anomalies (`+3` to `+6 °C`), dry northwesterly flow over Indo-Gangetic Plain, localized eastern convective signatures (`95.6%` in MAM). |
| **Total / Mean** | — | **`1,826`** | **`100.00%`** | **Mean `95.08%`** | **`24.68 d`** | Overall mean spell length across all regimes (`24.68` days); minimum diagonal persistence `91.81%`. |

*(Note: Phase 9 prose Section 1 & 5 originally misstated K-Means K=4 counts as `[591, 503, 435, 297]` and minimum persistence as `≥93.9%`; Phase 9B audit confirmed those draft numbers were incorrect and established `[232, 716, 537, 341]` and `91.81%` minimum / `95.08%` mean persistence directly from CSV.)*

---

## 9. Temporal Persistence and Transition Analysis

### 9.1 Daily Transition Counts and Row-Normalized Probabilities (`N = 1,825` transitions)
Verified directly from `appA_K-Means_k4` and `GET /api/regimes/transitions`:

| From \ To | Post-Monsoon (`0`) | SW Monsoon (`1`) | Winter (`2`) | Pre-Monsoon (`3`) | Outgoing Total |
|---|---:|---:|---:|---:|---:|
| **Post-Monsoon (`0`)** | `213` (**`91.81%`**) | `3` (`1.29%`) | `15` (`6.47%`) | `1` (`0.43%`) | `232` |
| **SW Monsoon (`1`)** | `7` (`0.98%`) | `703` (**`98.18%`**) | **`0` (`0.00%`)** | `6` (`0.84%`) | `716` |
| **Winter (`2`)** | `10` (`1.87%`) | **`0` (`0.00%`)** | `514` (**`95.90%`**) | `12` (`2.24%`) | `536` |
| **Pre-Monsoon (`3`)** | `2` (`0.59%`) | `10` (`2.93%`) | `7` (`2.05%`) | `322` (**`94.43%`**) | `341` |

- **Zero Direct Winter $\leftrightarrow$ Southwest Monsoon Transitions:** Observed transitions between `Winter (2)` and `Southwest Monsoon (1)` equal **`0` in both directions** across the 5-year sequence.
- **Interannual Recurrence (2021–2025):** Every regime recurs in every calendar year with per-year counts (`[Post-Monsoon, SW Monsoon, Winter, Pre-Monsoon]`): `2021: [49, 150, 89, 77]`, `2022: [50, 151, 108, 56]`, `2023: [53, 130, 103, 79]`, `2024: [44, 136, 115, 71]`, `2025: [36, 149, 122, 58]`. Interannual percentage standard deviations span **`1.63` to `3.06` percentage points** (`< 3.5` pp bound verified in `tests/test_audit_phase9.py`).
- **Interpretation Constraint:** High persistence (`95.08%` mean), zero Winter $\leftrightarrow$ Monsoon jumps, and annual recurrence describe **empirical properties of the retrospective Approach A historical classification**, driven largely by orbital solar insolation and land–sea thermal inertia—not causal proof or a future forecasting guarantee.

---

## 10. Backend and Frontend Architecture

Designed in Phase 10A (`phase10a_web_application_architecture.md`) and implemented in Phases 10B–10C without duplicating multi-gigabyte NetCDF or feature-matrix binaries onto `C:`:

### 10.1 FastAPI Backend (`backend/`)
- **Stack:** Python `3.12.4`, FastAPI `0.165.0`, Uvicorn `0.55.0`, Pydantic `2.14.4`, NumPy `2.5.4`, Pandas `3.1.1`.
- **Caching Strategy (`backend/app/core/data_loader.py`):** Thread-safe singleton `DataCache` loads lightweight artifacts at startup (`cluster_assignments_2021_2025.csv`, `multi_year_clustering_metrics_summary.csv`, `pca_models_and_scores_2021_2025.pkl`; `~55 MB` total RAM, `~1 s` init), lazily loads `physical_composites_*.npz` (`~4.4–5.7 MB` each) on request, and never loads the `1.16 GB` feature matrices or `697 MB` NetCDF stack into memory. (`DataCache.get_daily_snapshot()` exists as an internal method for on-demand NetCDF slicing but has no active API router endpoint.)
- **Implemented API Endpoints (GET-only, NaN/Inf-sanitized JSON + path-traversal-guarded `.png` figure serving):**
  - `GET /api/health` — Server health & artifact existence check (`assignments_csv`, `metrics_csv`, `pca_model`, `primary_composites`, `clustering_figures`, `archive_accessible`).
  - `GET /api/dataset` — Project metadata, `125×121` domain, `2021-01-01..2025-12-31` range, variable inventory, primary model metadata.
  - `GET /api/regimes` & `GET /api/regimes/distribution` — Four regimes, day counts, yearly and IMD seasonal breakdowns.
  - `GET /api/daily/{date}` — Regime lookup for any valid date in `2021-01-01..2025-12-31` plus all `36` archived experiment columns (`400` out-of-range, `422` malformed).
  - `GET /api/regimes/transitions` — Transition counts, probabilities, persistence, mean durations, `total_transitions = 1825`.
  - `GET /api/regimes/composites` & `GET /api/regimes/{id}/composites` — Available composite models and `125×121` absolute & anomaly arrays for `10` variables (`400` for invalid `regime_id`).
  - `GET /api/models/pca` & `GET /api/models/metrics` — Approach A & B PCA explained variance (`75` PCs), `k_targets`, `primary_model`, and optional `?include_all=true` for all `192` configurations.
  - `GET /api/figures/{clustering,pca,eda}/{filename}` — Pre-rendered diagnostic PNG figures (`400` on traversal/`.txt`, `404` if missing).
  - `GET /`, `/docs`, `/redoc`, `/openapi.json`.

### 10.2 React + Vite Frontend (`frontend/`)
- **Stack:** React `^19.3.1`, Vite `^8.4.0`, `react-router-dom ^7.18.7`, `@tanstack/react-query ^5.108.4`, `recharts ^3.11.2`, `lucide-react ^1.83.0` (`axios ^1.21.1` listed in `package.json` but `services/api.js` uses native `fetch` via `VITE_API_BASE_URL` or `/api` Vite proxy).
- **Layout & Visual System:** Fixed midnight-navy sidebar (`#0d1428`, collapsing to `56px` at `<=1024px`), sticky white topbar with live `API connected` indicator, custom CSS design system (`design-system.css`), consistent regime color tokens (`Post-Monsoon` teal `#0d9488`, `Southwest Monsoon` cyan `#0891b2`, `Winter` indigo `#6366f1`, `Pre-Monsoon` amber `#d97706`).
- **Six Implemented Pages:**
  1. **Dashboard (`/dashboard`, [Dashboard.jsx](../frontend/src/pages/Dashboard.jsx)):** Study summary cards, 4-regime summary table, Recharts Donut/Pie frequency distribution, stacked yearly regime bar chart (`2021–2025`), primary model evaluation strip, and 6-step methodology summary.
  2. **Interactive Weather Map (`/map`, [MapPage.jsx](../frontend/src/pages/MapPage.jsx)):** Client-side HTML5 `<canvas>` (`121×125` grid with latitude axis flip) rendering spatial composites across all 4 regimes, 10 variables, and `Absolute` / `Anomaly` modes, paired with color legend, physical regime description, and published 4-regime composite figure.
  3. **Daily Regime Explorer (`/explorer`, [Explorer.jsx](../frontend/src/pages/Explorer.jsx)):** Date picker (`2021-01-01` to `2025-12-31`), `Previous` / `Next` stepping, primary regime card + physical context, and 36-experiment assignment table for the selected day.
  4. **Regime Analytics (`/analytics`, [Analytics.jsx](../frontend/src/pages/Analytics.jsx)):** Regime population table, 100%-stacked IMD seasonal composition Recharts bar chart, yearly distribution chart + table (`2021–2025`), physical interpretation cards, and published yearly robustness figure.
  5. **Transition Analysis (`/transitions`, [Transitions.jsx](../frontend/src/pages/Transitions.jsx)):** Total transition count (`1,825`), per-regime persistence cards, row-normalized `4×4` probability heatmap table, raw transition counts table, physical findings (`0` Winter $\leftrightarrow$ SW Monsoon transitions), and published transition matrix PNG.
  6. **Model Performance (`/performance`, [Performance.jsx](../frontend/src/pages/Performance.jsx)):** Primary model evaluation strip, Approach A & Approach B Recharts PCA scree/cumulative curves, dynamic K=3 vs K=4 rationale table, Approach B exploratory qualification note, published clustering & PCA PNGs, and top 12 Approach A experiments sorted by seasonal ARI (out of `192`).

---

## 11. Validation and Software Quality Assurance

All automated validation results below are reported directly from the completed **Phase 10D application audit** ([phase10d_final_application_audit.md](./phase10d_final_application_audit.md)); no tests were re-executed during Phase 11B.

| Check / Suite (Phase 10D Audit) | Result | Coverage & Key Outcomes |
|---|---|---|
| **Backend API & Integrity Suite** (`pytest backend/tests`) | **`65 passed`**, `1` warning (`6.90s`) | Schema validation, boundary errors (`400`/`422`), figure traversal security, CSV/PCA/NPZ exact-value reconciliation (`starlette.testclient` `httpx` deprecation warning only). |
| **Scientific Pipeline Suite** (`pytest tests`) | **`48 passed, 26 subtests passed`** (`14.20s`) | CLI strictness, path resolution, $\sqrt{\cos(\phi)}$ weighting proof, August–Roche–Magnus formulas, multi-year reproducibility, and Phase 9B audit bounds (`test_audit_phase9.py`). |
| **Live API Value Verification** (`backend/tests/verify_live.py`) | **Exit code `0` (`MATCH`)** | Confirmed live `uvicorn` `/api/*` outputs match raw `D:` CSV counts `[232, 716, 537, 341]`, `2024-06-15`, PCA `k_targets`, `192` metrics rows, `1,825` transitions, and `125×121` composites. |
| **Frontend Linter** (`npm run lint` / `oxlint`) | **`0 errors`**, `25` warnings (`103ms`) | Warnings are unused imports/variables from initial scaffolding; zero syntax or runtime lint errors. |
| **Frontend Production Build** (`npm run build` / `vite build`) | **Exit code `0`** (`3.71s`) | Bundled `2,833` modules into `frontend/dist/` (`index-WWrv119M.js` `829.33 kB`, `index-DsXmcGCh.css` `10.16 kB`, `index.html` `0.97 kB`). |
| **Automated Headless Chrome CDP Audit (Production Preview)** | **PASS (`0` console, JS, log, or network failures)** | Served `frontend/dist/` via `npm run preview` backed by live `uvicorn`; verified all 6 routes load live API data, Recharts SVGs render, `121×125` Canvas draws `15,125` non-transparent pixels, 5 figure PNGs return `200 OK`, sidebar/map/date controls work, and both Desktop (`1440×900`) and Mobile (`390×844`) viewports have zero horizontal overflow (`scrollWidth <= innerWidth`). |

Phase 10D overall rating: **PASS WITH LIMITATIONS**.

---

## 12. Scientific Interpretation and Limitations

1. **Reanalysis Product, Not Direct Station Observations:** ERA5 combines global observations (satellites, radiosondes, aircraft, surface buoys) with ECMWF IFS (Cy41r2) 4D-Var assimilation. Each `0.25°` (`~28 km`) grid cell represents an area-averaged atmospheric state that smooths local convective extremes, urban microclimates, and steep orographic gradients over the Himalayas and Western Ghats.
2. **Rectangular Bounding Box Domain:** The `6°N–37°N, 68°E–98°E` box includes ocean basins (Arabian Sea, Bay of Bengal, northern Indian Ocean) and non-Indian landmass rather than a country-boundary mask. Marine atmospheric variables strongly influence EOF patterns and regime centroids.
3. **Retrospective Descriptive Classification, Not Operational Forecasting:** The system assigns historical days (`2021–2025`) to statistical clusters and tabulates empirical transition frequencies. It makes no prognostic numerical weather forecasts and should not be used operationally for real-time warnings.
4. **Solar Seasonality Anchor in Approach A:** Retaining 5-year temporal-mean anomalies preserves the annual solar insolation cycle and land–sea thermal contrast. High persistence (`95.08%`), zero Winter $\leftrightarrow$ SW Monsoon jumps, and annual cycling are largely structured by astronomical seasonality rather than emerging from unconstrained chaotic turbulence.
5. **Interpretive Regime Nomenclature:** Cluster names (`Post-Monsoon`, `Southwest Monsoon`, `Winter`, `Pre-Monsoon`) are meteorological interpretations assigned after inspecting empirical composites and seasonal contingency—not preset boundary constraints during K-Means optimization.
6. **Weak Cluster Geometry in Approach B:** Approach B (`Silhouette = 0.0628`, `ARI = 0.0113`) demonstrates that sub-monthly synoptic anomalies lack discrete well-separated clusters; forcing $K$-Means Voronoi boundaries across a continuous distribution yields unstable partitions (mean spell `3.60` days).
7. **Grid-Resolution, Sub-Grid Physics, and Sampling Horizon Limits:** Five years (`1,826` days) captures interannual recurrence across `2021–2025` but covers limited ENSO/IOD realizations compared to a 30-year WMO climatological normal. Furthermore, `0.25°` horizontal resolution and daily averaging cannot resolve short-lived mesoscale convective gusts or diurnal extreme precipitation peaks.

---

## 13. Known Issues and Technical Debt

1. **Temperature Unit Metadata Defect (Confirmed in Phase 11A.1 — Critical Disclosure):**
   - **Ground truth:** `preprocess_yearly.py` converts `t2m` and `d2m` to Celsius (`- 273.15`, NetCDF `units: "degree_Celsius"`), and `multi_year_clustering.py` stores raw Celsius values (`-35.03` to `+41.48 °C`) in `physical_composites_*.npz` (and labels static Figure 5 `"°C"`).
   - **Defect:** `VARIABLE_UNITS` in [backend/app/core/config.py](../backend/app/core/config.py#L105-L109), `VARIABLE_META` in [frontend/src/utils/regimes.js](../frontend/src/utils/regimes.js#L59-L63), and the unit test assertion on line `270` of [backend/tests/test_endpoints.py](../backend/tests/test_endpoints.py#L270) erroneously specify `"K"`. Consequently, `GET /api/regimes/{id}/composites` returns **Celsius numerical values tagged `"unit": "K"`**, and `ColorLegend` on `MapPage` displays labels such as `Temperature (Mean) · K` alongside Celsius extrema (e.g., `-26.3` to `36.0`).
   - **Resolution status:** Left unmodified during Phase 11A.1/11B per strict read-only preservation rules; requires changing `"K"` $\to$ `"°C"` in those three locations once edits are approved.
2. **Map Canvas Geographic Context & Legend Details:** `MapPage.jsx` renders the `125×121` composite raster cleanly on `<canvas>` with corner bounds (`6°N–37°N, 68°E–98°E`), without vector coastline/political boundary overlays or active pixel-hover tooltips (`hoveredCell` state in `MapPage.jsx:141` is unused).
3. **Outdated Pilot / 10-Year Horizon in Legacy Docs:** [README.md](../README.md) and `docs/` (`architecture.md`, `methodology.md`, `workflow.md`) still present the earlier 2024 pilot and planned `2015–2024` 10-year acquisition plan as primary context; updating them requires explicit approval.
4. **Non-Blocking Frontend Debt:** `oxlint` reports `25` unused-import/variable warnings across frontend pages/components; production bundle `index-WWrv119M.js` is `829.33 kB` (>500 kB Vite advisory due to Recharts); `axios` is installed in `package.json` but unused (`api.js` uses `fetch`); mobile (`390px`) seasonal bar labels in `Analytics.jsx` are slightly tight horizontally.
5. **Local Development Security & Exposure Scope:** The FastAPI service has no authentication or rate limiting and restricts CORS origins to local development ports (`localhost`/`127.0.0.1` ports `5173`, `3000`). The `DataCache.get_daily_snapshot()` NetCDF reader has no exposed router endpoint.
6. **Minor Legacy Narrative Inconsistencies:** `phase9_clustering_2021_2025.md` retains uncorrected prose numbers in Sections 1/5 superseded by `phase9b_independent_scientific_audit.md`, and `phase9b` line 48/189 loosely refers to `11` composite variables when actual composite `.npz` files store `10` (`dewpoint_mean` excluded).

---

## 14. Conclusion

The **SIH26069 Weather Regime Discovery** project delivers a reproducible, scientifically audited five-year (`2021–2025`, `1,826`-day) ERA5 classification system and a functional FastAPI + React/Vite web platform. Independent verification confirms that spatial $\sqrt{\cos(\phi)}$ weighting, PCA reduction (`54.90%` EOF1; `80.28%` in `12` PCs), `192`-model clustering evaluation, and the four identified South Asian weather regimes (`Post-Monsoon`, `Southwest Monsoon`, `Winter`, `Pre-Monsoon`, `0` Winter $\leftrightarrow$ SW Monsoon transitions) are grounded in verifiable artifacts on disk. Addressing the remaining temperature unit metadata defect (`"K"` $\to$ `"°C"`) and clearly scoping historical pilot docs will bring all software metadata into full alignment with the underlying scientific dataset.

---

## 15. Reproducibility and Artifact References

### 15.1 Authoritative Data & Model Artifacts
- **Hourly GRIBs (`D:`):** `D:\ERA5_Raw_Archive\era5_india_hourly_{2021..2025}.grib` (`~1.86–1.87 GB` each) *(raw internal GRIB message checksums were not re-hashed in Phase 11A; derived daily NetCDFs were directly verified)*.
- **Daily Processed NetCDFs (`D:`):** `D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc` (`1,826` days total, `125×121`, `11` variables).
- **Five-Year Feature Matrices (`D:`):** `D:\ERA5_Raw_Archive\processed\features\feature_matrix_annual_anom_2021_2025.npz` (`603.3 MB`) and `feature_matrix_monthly_anom_2021_2025.npz` (`609.4 MB`).
- **Five-Year PCA Archive (`C:`):** `models\pca_models_and_scores_2021_2025.pkl` (`56.3 MB`).
- **Five-Year Clustering Outputs (`D:`):** `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\`:
  - `assignments\cluster_assignments_2021_2025.csv` (`203,192` bytes, `1826×40`)
  - `metrics\multi_year_clustering_metrics_summary.csv` (`124,282` bytes, `192×25`)
  - `models\all_fitted_clustering_models_2021_2025.pkl` (`8,533,403` bytes, `192` models)
  - `composites\physical_composites_{Approach_A_KMeans_K4,Approach_A_KMeans_K5,Approach_A_Ward_K4,Approach_B_KMeans_K4}.npz`
  - `figures\01..05*.png` (8 clustering diagnostic and composite figures)
- **PCA Figures & Text Report (`C:`):** `reports\pca_2021_2025\` and [reports/pca_report_2021_2025.txt](./pca_report_2021_2025.txt).

### 15.2 Core Source & Audit References
- **Scientific Pipeline:** [weather_regimes/preprocessing/preprocess_yearly.py](../weather_regimes/preprocessing/preprocess_yearly.py), [weather_regimes/features/feature_matrix.py](../weather_regimes/features/feature_matrix.py), [weather_regimes/clustering/eof_pca.py](../weather_regimes/clustering/eof_pca.py), [weather_regimes/clustering/multi_year_clustering.py](../weather_regimes/clustering/multi_year_clustering.py).
- **Web Application:** [backend/app/main.py](../backend/app/main.py), [backend/app/core/config.py](../backend/app/core/config.py), [backend/app/core/data_loader.py](../backend/app/core/data_loader.py), [frontend/src/App.jsx](../frontend/src/App.jsx), [frontend/src/services/api.js](../frontend/src/services/api.js).
- **Audit Reports:** [phase9b_independent_scientific_audit.md](./phase9b_independent_scientific_audit.md), [phase10b_backend_completion.md](./phase10b_backend_completion.md), [phase10c_frontend_completion.md](./phase10c_frontend_completion.md), [phase10d_final_application_audit.md](./phase10d_final_application_audit.md), [phase11a1_scientific_discrepancy_verification.md](./phase11a1_scientific_discrepancy_verification.md).

### 15.3 Application Launch Commands
```powershell
# Terminal 1 — FastAPI Backend
Set-Location "<PROJECT_ROOT>"
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — React + Vite Frontend (dev server with /api proxy)
Set-Location "<PROJECT_ROOT>\frontend"
npm run dev
```
*(Open `http://localhost:5173`. Production bundle may also be built with `npm run build` and served via `npm run preview`.)*
