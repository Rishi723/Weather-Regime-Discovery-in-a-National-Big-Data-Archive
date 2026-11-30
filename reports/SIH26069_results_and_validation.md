# SIH26069 — Results and Validation: Five-Year Weather Regime Discovery Over India

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Executed Study Period:** `2021-01-01` to `2025-12-31` (`1,826` daily samples)  
**Companion Documents:** [SIH26069_final_technical_report.md](./SIH26069_final_technical_report.md) · [SIH26069_scientific_methodology.md](./SIH26069_scientific_methodology.md)  

---

## 1. Dataset and Preprocessing Summary

The executed five-year pipeline processes five yearly ECMWF ERA5 hourly GRIB archives (`era5_india_hourly_{2021..2025}.grib`, `~1.86–1.87 GB` each) on `D:\ERA5_Raw_Archive\` into five CF-annotated daily NetCDF4 datasets (`D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc`, `145.6–146.5 MB` each):

- **Total Daily Samples:** **`1,826` days** (`2021`: `365`; `2022`: `365`; `2023`: `365`; `2024`: `366` leap year; `2025`: `365`).
- **Grid Geometry:** `125` latitudes (`6.00°N–37.00°N`) × `121` longitudes (`68.00°E–98.00°E`) at `0.25°` resolution = **`15,125` grid cells** per variable per day (rectangular domain, not a country land mask).
- **Variable Inventory:** `11` derived daily variables (`temperature_mean`, `temperature_min`, `temperature_max`, `dewpoint_mean` in **`°C`**; `relative_humidity_mean` in `%`; `precipitation_total_mm` in `mm/day`; `wind_speed_mean`, `wind_u_mean`, `wind_v_mean` in `m/s`; `mean_sea_level_pressure_hpa` in `hPa`; `cloud_cover_mean` in `[0, 1]`), with zero missing or non-finite entries.

*(Note: Historical documentation in [README.md](../README.md) and `docs/` refers to the `366`-day `2024` pilot and an uncompleted `2015–2024` 10-year plan; those metrics are superseded by the five-year `2021–2025` results below.)*

---

## 2. Feature Matrix Dimensions and Anomaly Approaches

Six core predictors (`temperature_mean` after $r > 0.992$ temperature collinearity pruning, `relative_humidity_mean`, $\ln(1 + P)$, `wind_u_mean`, `wind_v_mean`, `mean_sea_level_pressure_hpa`) were flattened across `15,125` grid points and concatenated horizontally into two compressed `float32` archives on `D:\ERA5_Raw_Archive\processed\features\`:

| Archive File | Anomaly Definition | Matrix Shape (`X`) | Precision | File Size | Spatial Weight Verified |
|---|---|---:|:---:|---:|---|
| `feature_matrix_annual_anom_2021_2025.npz` | **Approach A** (5-year temporal grand-mean anomaly) | `1,826 × 90,750` | `float32` | `603,288,813` bytes | `w(φ) = sqrt(clip(cos(φ), 0, 1))` (`max diff = 0.00e+00`) |
| `feature_matrix_monthly_anom_2021_2025.npz` | **Approach B** (5-year calendar-month climatological anomaly) | `1,826 × 90,750` | `float32` | `609,378,824` bytes | `w(φ) = sqrt(clip(cos(φ), 0, 1))` (`max diff = 0.00e+00`) |

---

## 3. PCA Variance Results for Approaches A and B

Randomized Singular Value Decomposition (SVD) Principal Component Analysis (`n_components=75`, `random_state=42`) was fit on both `1,826 × 90,750` matrices and archived in `models\pca_models_and_scores_2021_2025.pkl` (`56,292,875` bytes). PCA retained **`75` components** (`scores_annual`, `scores_monthly`, each `1,826 × 75`), while clustering operated on selected variance-threshold subsets:

| Metric / Variance Threshold | Approach A (Grand-Mean Anomaly) | Approach B (Monthly Climatological Anomaly) |
|---|---:|---:|
| **EOF1 Explained Variance** | **`54.90%`** (`54.8977%`) | **`16.68%`** (`16.6789%`) |
| **EOF2 Explained Variance** | `8.30%` | `6.69%` |
| **EOF3 / EOF4 Explained Variance** | `4.57%` / `2.17%` | `5.51%` / `5.07%` |
| **Top-4 / Top-10 Cumulative Variance** | `69.94%` / `78.52%` | `33.95%` / `52.35%` |
| **~75% Variance Subset** | `8` PCs (`76.21%`) | `36` PCs (`75.11%`) |
| **~80% Variance Subset (Primary Clustering Space)** | **`12` PCs (`80.28%`, `80.2753%`)** | **`53` PCs (`80.14%`, `80.1391%`)** |
| **~85% Variance Target / Max Retained** | `21` PCs (`85.14%`) | **`75` PCs (`84.12%`, all retained PCs)** |

Because Approach A retains the planetary seasonal cycle, a single leading mode (`EOF1 = 54.90%`) dominates the variance spectrum and `12` PCs capture `80.28%` of total variance. Removing the monthly climatology in Approach B flattens the eigenvalue spectrum (`EOF1 = 16.68%`), requiring `53` PCs to reach `80.14%` and `75` PCs to reach `84.12%`.

---

## 4. The 192-Configuration Clustering Experiment

All `192` configurations (`2` anomaly approaches × `4` PC subsets × `4` algorithms × `6` cluster counts $K \in \{3..8\}$) ran on the full `1,826`-day score matrices (`random_state=42`) and completed with `status == "OK"` in `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\metrics\multi_year_clustering_metrics_summary.csv`.

### Key Comparative Configurations (Audited in Phase 9B & Metrics CSV)

| Experiment ID | Approach & Algorithm | PCs | $K$ | Silhouette ↑ | Davies–Bouldin ↓ | Calinski–Harabasz ↑ | Seasonal ARI ↑ | Seasonal NMI ↑ | Mean Run (d) |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **`Approach_A_80pct_12_PCs_K-Means_K4` (Primary)** | Approach A · K-Means | `12` | **`4`** | **`0.3310`** | **`1.2488`** | **`1389.13`** | **`0.5937`** | **`0.6190`** | **`24.68`** |
| `Approach_A_80pct_12_PCs_K-Means_K3` | Approach A · K-Means | `12` | `3` | `0.3485` | `1.1707` | `1768.83` | `0.5213` | `0.5247` | `28.98` |
| `Approach_A_80pct_12_PCs_Agglomerative_Ward_K4` | Approach A · Ward | `12` | `4` | `0.3179` | `1.2947` | `1348.32` | `0.5922` | `0.6320` | `32.04` |
| `Approach_A_80pct_12_PCs_K-Means_K5` | Approach A · K-Means | `12` | `5` | `0.2600` | `1.4872` | `1213.70` | `0.5453` | — | `17.2` |
| `Approach_B_80pct_53_PCs_K-Means_K4` | Approach B · K-Means | `53` | `4` | `0.0628` | `2.9993` | `149.26` | `0.0113` | `0.0105` | `3.60` |

---

## 5. Selected Primary Model and Selection Rationale

The primary operational research model is **`Approach_A_80pct_12_PCs_K-Means_K4`** (`cluster_assignments_2021_2025.csv`, column `appA_K-Means_k4`):

- **Why $K=4$ was preferred to $K=3$:** While `K=3` yields higher purely geometric separation (`Silhouette 0.3485` vs. `0.3310`; `DB 1.1707` vs. `1.2488`), Phase 9B seasonal contingency auditing demonstrated that `K=3` merges two physically opposing regimes—`289` days of dry continental `Winter (JF)` (`97.6%` of JF) and `323` days of cyclonically active `Post-Monsoon (OND)` (`70.2%` of OND)—into a single cluster, depressing seasonal ARI from **`0.5937` (`K=4`)** to **`0.5213` (`K=3`)**. Choosing $K=4$ sacrifices `-0.0175` in Silhouette score to preserve meteorological completeness across all four South Asian macro-circulation regimes.
- **Comparison with Ward $K=4$:** `Agglomerative_Ward` at $K=4$ (`Silhouette 0.3179`, `ARI 0.5922`, `mean persistence 96.25%`) produces highly consistent regime partitions, corroborating that the four-regime structure is not an artifact of K-Means initialization alone.

---

## 6. Four-Regime Counts, Percentages, Persistence, and Mean Durations

Verified values for **`Approach_A_80pct_12_PCs_K-Means_K4`** (`1,826` days total):

| Cluster Index | Regime | Days | Share | Persistence ($T_{ii}$) | Mean Duration | Notable Physical / Spell Attribute |
|---:|---|---:|---:|---:|---:|---|
| `0` | **Post-Monsoon** | `232` | `12.71%` | `91.81%` | `12.21 days` | Retreating monsoon & Northeast Monsoon bay flow (`99.6%` in OND). |
| `1` | **Southwest Monsoon** | `716` | `39.21%` | `98.18%` | `55.08 days` | Active summer monsoon, Somali Jet (`12–18 m/s`), North Indian trough; **longest spell `151` days in `2022`**. |
| `2` | **Winter** | `537` | `29.41%` | `95.90%` | `23.35 days` | Continental anticyclone, positive MSLP ridge, suppressed rainfall, cool anomalies. |
| `3` | **Pre-Monsoon** | `341` | `18.67%` | `94.43%` | `17.95 days` | Intense northwest heating, thermal low, dry continental flow (`95.6%` in MAM). |
| **Total / Mean** | — | **`1,826`** | **`100.00%`** | **Mean `95.08%`** | **`24.68 days`** | Minimum persistence **`91.81%`**; cluster balance `12.71%–39.21%`. |

*(Historical Audit Correction: Prose narratives in Sections 1 and 5 of `phase9_clustering_2021_2025.md` misquoted cluster balance as `16.3%–32.4%`, counts as `[591, 503, 435, 297]`, and min persistence as `>=93.9%`; Phase 9B audited and corrected those to the exact CSV values tabulated above.)*

---

## 7. Transition Statistics and Yearly Stability

Across `1,825` consecutive daily transitions (`2021-01-01` to `2025-12-31`):

- **Overall Transition Summary:** Total transitions = **`1,825`**; mean diagonal persistence = **`95.08%`**; overall mean uninterrupted run duration = **`24.68` days**.
- **Zero Direct Winter $\leftrightarrow$ Southwest Monsoon Transitions:** Observed daily transitions from `Winter (2)` directly to `Southwest Monsoon (1)` and from `Southwest Monsoon (1)` directly to `Winter (2)` are both identically **`0` (`0.00%`)**. Daily switching proceeds through intermediate seasonal transition regimes (`Winter → Pre-Monsoon → SW Monsoon → Post-Monsoon → Winter`).
- **Interannual Recurrence & Stability (`2021–2025`):**

| Year | Post-Monsoon (`0`) | SW Monsoon (`1`) | Winter (`2`) | Pre-Monsoon (`3`) | Annual Total |
|---|---:|---:|---:|---:|---:|
| `2021` | `49` | `150` | `89` | `77` | `365` |
| `2022` | `50` | `151` | `108` | `56` | `365` |
| `2023` | `53` | `130` | `103` | `79` | `365` |
| `2024` | `44` | `136` | `115` | `71` | `366` |
| `2025` | `36` | `149` | `122` | `58` | `365` |
| **5-Year Total** | **`232` (`12.71%`)** | **`716` (`39.21%`)** | **`537` (`29.41%`)** | **`341` (`18.67%`)** | **`1,826`** |

Interannual percentage standard deviations across the five years span **`1.63` to `3.06` percentage points** (verified `< 3.5` pp in `tests/test_audit_phase9.py`), demonstrating that no regime is an isolated single-year artifact.

---

## 8. Approach B Comparative Findings and Limitations

Under **Approach B** (`53` PCs, `80.14%` variance, $K=4$ K-Means):
- **Measured Metrics:** `Silhouette = 0.0628`, `Davies–Bouldin = 2.9993`, `Calinski–Harabasz = 149.26`, `Seasonal ARI = 0.0113`, `Seasonal NMI = 0.0105`, `mean spell duration = 3.60 days`.
- **Interpretation:** Removing the monthly climatological background leaves sub-monthly transient synoptic anomalies whose phase-space density is continuous and quasi-unimodal rather than separated into distinct potential wells. Consequently, K-Means imposes geometric Voronoi partitions across high-density boundaries, producing near-zero Silhouette separation (`0.0628`) and short `~3.6`-day transient spells. Consistent with the Phase 9B audit, Approach B is classified strictly as an **exploratory decomposition of high-frequency synoptic variability**, not a validated discrete synoptic-regime solution.

---

## 9. Scientific Validation and Independent Audit Evidence

Reported from prior validation phases (Phase 9B audit and Phase 10D test run; **not re-executed during Phase 11C**):

- **Phase 9B Independent Scientific Audit ([phase9b_independent_scientific_audit.md](./phase9b_independent_scientific_audit.md)):** Independently recomputed all `Silhouette`, `Davies–Bouldin`, `Calinski–Harabasz`, `ARI`, `NMI`, transition matrices, spell durations, and interannual variances directly from saved PCA scores and assignments (`differences <= 4.8 × 10^-3` on CH / `<= 4.5 × 10^-5` on normalized scores), verified composite anomalies across MSLP (`-9.24` to `+11.73 hPa`), precipitation (`-15.11` to `+19.02 mm/day`), and wind vectors, and corrected earlier Phase 9 prose discrepancies.
- **Automated Scientific Pipeline Test Suite (`tests/`):** Reported in Phase 10D as **`48` passed, `26` subtests passed** (`14.20s`), covering configuration, path resolution, August–Roche–Magnus RH, `log1p(P)`, $\sqrt{\cos(\phi)}$ weighting proofs (`test_features_and_area_weighting.py`), multi-year clustering reproducibility, and Phase 9B quantitative bounds (`test_audit_phase9.py`).
- **Phase 11A.1 Bitwise Weight Verification:** Direct array check on `feature_matrix_annual_anom_2021_2025.npz` confirmed `max_abs_diff = 0.00e+00` between stored `X` and `(anom / sigma) * sqrt(cos(lat))`.

---

## 10. Software and Application Validation Evidence (Phase 10D Reported Results)

Reported directly from the completed Phase 10D application audit ([phase10d_final_application_audit.md](./phase10d_final_application_audit.md); **not re-executed during Phase 11C**):

- **Backend Test Suite (`backend/tests`):** **`65` passed**, `1` Starlette `httpx` deprecation warning (`6.90s`).
- **Live API / Source-Artifact Consistency (`backend/tests/verify_live.py`):** Exited `0`; all live HTTP endpoints matched source CSVs (`232, 716, 537, 341`), `2024-06-15` regime lookup, PCA `k_targets`, `192` metrics rows, `1,825` transitions, and `125×121` composite shapes.
- **Frontend Production Build (`npm run build`):** Succeeded (`exit code 0`, `3.71s`, `2,833` modules bundled into `frontend/dist/`).
- **Frontend Linter (`oxlint`):** **`0` errors** and `25` non-blocking unused-import/variable warnings (`103ms`).
- **Automated Headless Chrome CDP Audit (Production Preview):** Serving `frontend/dist/` via `npm run preview` backed by live `uvicorn` produced **`0` console errors**, **`0` uncaught JavaScript exceptions**, **`0` log errors**, and **`0` failed network requests**. All six routes (`/dashboard`, `/map`, `/explorer`, `/analytics`, `/transitions`, `/performance`) loaded live API data, rendered charts/canvases/static figures, responded properly to sidebar navigation, map controls, and date selection, and exhibited zero horizontal page overflow (`scrollWidth <= innerWidth`) across both Desktop (`1440×900`) and Mobile (`390×844`) viewports.

---

## 11. Known Defects and Remaining Verification Limitations

### 11.1 Confirmed Application Defect (Temperature Units — Left Unmodified in Phase 11C)
Physical composite arrays in `physical_composites_*.npz` store `temperature_mean`, `temperature_min`, and `temperature_max` in **degrees Celsius (`°C`)** (resulting from `- 273.15` conversion in `preprocess_yearly.py`). However, backend `VARIABLE_UNITS` ([config.py](../backend/app/core/config.py#L105-L109)), frontend `VARIABLE_META` ([regimes.js](../frontend/src/utils/regimes.js#L59-L63)), and a backend unit test assertion (`test_endpoints.py:270`) currently label these variables as **`"K"`**. Consequently, `GET /api/regimes/{id}/composites` returns numerical Celsius values paired with `"unit": "K"`, and the `MapPage` legend currently displays an incorrect `"K"` unit label alongside Celsius ranges (e.g., `-26.3` to `36.0`). This defect has **not** been modified during Phase 11C and remains open until code edits are authorized.

### 11.2 Unverified Evidence & Scope Limitations
- **Raw Hourly GRIB Checksums:** Raw hourly GRIB internal message checksums and `download_manifest.json` SHA-256 hashes for `2021–2025` were not independently re-hashed during Phases 11A–11C (file sizes on `D:` and all five derived daily NetCDFs were directly inspected).
- **Composite Archive Depth:** Structural key integrity (`35` keys, `10` variables) was verified across all four composite `.npz` archives, while explicit min/max temperature bounds (`-35.03` to `+41.48 °C`) were numerically inspected on the primary `physical_composites_Approach_A_KMeans_K4.npz` file.
- **Full 192-Row Metrics Inspection:** All `192` rows in `multi_year_clustering_metrics_summary.csv` were verified for row count (`192`) and completion status (`192/192` `"OK"`), whereas individual metric reconciliation focused on the `80%`-variance slice, K=3 / K=4 / Ward K=4 / Approach B K=4 audited configurations, and Top-10 composite rankings rather than manual verification of every sensitivity row.
- **Other Technical Debt:** Legacy `README.md`/`docs/` horizon wording (`2024` pilot / `2015–2024` plan), `25` non-blocking `oxlint` warnings, `829.33 kB` Recharts JS chunk size, absence of vector map coastlines/hover tooltips on `MapPage`, and local-dev-only CORS/unauthenticated API configuration.

---

## 12. Overall Interpretation and Conclusions

Within the `2021–2025` (`1,826`-day) ERA5 reanalysis archive over `6°N–37°N, 68°E–98°E`, unsupervised PCA (`12` PCs, `80.28%` variance) and K-Means (`K=4`) on area-weighted 5-year grand-mean anomalies (**Approach A**) consistently recover four physically interpretable, seasonally anchored circulation regimes (`Post-Monsoon`, `Southwest Monsoon`, `Winter`, `Pre-Monsoon`) with high daily persistence (`95.08%` mean), zero direct Winter $\leftrightarrow$ Southwest Monsoon jumps, and bounded interannual share variation (`1.63–3.06` percentage points). Removing the monthly seasonal cycle (**Approach B**) demonstrates that residual sub-monthly fluctuations behave as a continuous spectrum (`Silhouette = 0.0628`, `3.60`-day mean spell) rather than discrete clusters. Both the scientific artifacts and the web exploration platform (`PASS WITH LIMITATIONS` in Phase 10D) are verified for retrospective meteorological research, subject to resolving the disclosed `°C`/`K` web metadata unit bug and avoiding forecasting or causal claims.
