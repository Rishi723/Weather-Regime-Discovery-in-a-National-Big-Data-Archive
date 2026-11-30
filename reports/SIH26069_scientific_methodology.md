# SIH26069 — Scientific Methodology: Five-Year Weather Regime Discovery Over India

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Executed Study Period:** `2021-01-01` to `2025-12-31` (`1,826` daily samples)  
**Spatial Domain:** `6.00°N–37.00°N`, `68.00°E–98.00°E` (`125 × 121` regular `0.25°` grid)  
**Companion Documents:** [SIH26069_final_technical_report.md](./SIH26069_final_technical_report.md) · [SIH26069_results_and_validation.md](./SIH26069_results_and_validation.md)  

---

## 1. Study Design and Research Objective

This study develops and evaluates a reproducible, unsupervised statistical-learning methodology to identify recurrent large-scale atmospheric circulation regimes from multi-year atmospheric reanalysis archives over South Asia. Rather than relying solely on fixed calendar boundaries such as the four India Meteorological Department (IMD) seasons—Winter (January–February, `JF`), Pre-Monsoon (March–May, `MAM`), Southwest Monsoon (June–September, `JJAS`), and Post-Monsoon (October–December, `OND`)—the pipeline discovers clusters directly in reduced Empirical Orthogonal Function (EOF) / Principal Component Analysis (PCA) spaces constructed from multivariate physical surface fields.

The design explicitly separates **retrospective descriptive weather-regime discovery** from **operational forecasting** and **causal attribution**. All identified regimes represent historical statistical partitions of multivariate daily reanalysis states (`2021–2025`) rather than predictive weather forecasts or proofs of unconstrained causal atmospheric dynamics. Earlier single-year prototyping on `2024` (`366` days) and a previously sketched `2015–2024` ten-year acquisition roadmap are treated strictly as historical predecessor context; all methodology steps documented here correspond to the executed five-year (`2021–2025`) pipeline implementation.

---

## 2. ERA5 Reanalysis Data Source and Temporal Coverage

Primary meteorological data are obtained from the **European Centre for Medium-Range Weather Forecasts (ECMWF) ERA5 Hourly Reanalysis on Single Levels** (`reanalysis-era5-single-levels`) distributed by the Copernicus Climate Data Store (CDS).

- **Reanalysis Nature:** ERA5 is a global numerical model–data synthesis generated via four-dimensional variational data assimilation (`4D-Var`, ECMWF Integrated Forecasting System `Cy41r2`) rather than direct meteorological station measurements. Each grid value represents an area-averaged atmospheric state over a `0.25° × 0.25°` cell (~`28 km × 28 km`), smoothing localized convective bursts, urban heat islands, and sub-grid orography over the Himalayas and Western Ghats.
- **Temporal Coverage:** Five complete, contiguous Coordinated Universal Time (UTC) years from `2021-01-01` through `2025-12-31`, totaling **`1,826` daily samples** (`365` days in `2021`, `2022`, `2023`, and `2025`; `366` days in the `2024` leap year).
- **Seven Raw Input Variables:** Each yearly hourly GRIB archive (`era5_india_hourly_{year}.grib` on `D:\ERA5_Raw_Archive\`) contains seven surface variables (`24` hourly timestamps per UTC day):

| # | GRIB Short Name | Physical Quantity | Raw ERA5 Unit |
|:-:|:---|:---|:---:|
| 1 | `t2m` | 2-metre air temperature | $\text{K}$ |
| 2 | `d2m` | 2-metre dewpoint temperature | $\text{K}$ |
| 3 | `tp` | Total precipitation (1-hour accumulation step) | $\text{m}$ |
| 4 | `u10` | 10-metre zonal (eastward) wind component | $\text{m s}^{-1}$ |
| 5 | `v10` | 10-metre meridional (northward) wind component | $\text{m s}^{-1}$ |
| 6 | `msl` | Mean sea-level pressure (MSLP) | $\text{Pa}$ |
| 7 | `tcc` | Total cloud cover fraction | $[0, 1]$ |

---

## 3. Geographic Domain, Grid Resolution, and Spatial Representation

The spatial analysis covers a **rectangular latitude–longitude bounding box**:

- **Latitude extent ($\phi$):** `6.00°N` to `37.00°N` at `0.25°` spacing (`125` grid points).
- **Longitude extent ($\lambda$):** `68.00°E` to `98.00°E` at `0.25°` spacing (`121` grid points).
- **Total grid cells per variable:** $N_{\text{grid}} = 125 \times 121 = \mathbf{15,125}$ spatial locations.

**Representation Note:** This rectangular domain is **not** an India political boundary mask or land-only mask. It spans continental India together with adjacent oceanic basins (Arabian Sea, Bay of Bengal, northern Indian Ocean), Himalayan/Tibetan high terrain, and parts of neighbouring South Asian territories. Oceanic moisture/wind corridors (e.g., the cross-equatorial Somali Jet) and continental pressure centers therefore jointly shape the spatial state vectors.

---

## 4. Hourly-to-Daily Aggregation and Derived Meteorological Variables

Implemented in [preprocess_yearly.py](../weather_regimes/preprocessing/preprocess_yearly.py), each yearly hourly GRIB archive is split into instantaneous variables (`t2m`, `d2m`, `u10`, `v10`, `msl`, `tcc`) and forecast-step precipitation (`tp`) via `cfgrib`, verified to contain `expected_days × 24` unique timestamps, and aggregated over each `24`-hour UTC calendar day into **eleven derived daily variables** stored in `era5_india_daily_{year}.nc`:

| # | Derived Daily Feature | Formula / Aggregation over $h \in \{0,\dots,23\}$ | NetCDF Unit | Predictor Role |
|:-:|:---|:---|:---:|:---|
| 1 | `temperature_mean` | $\frac{1}{24}\sum_h (T_h - 273.15)$ | `degree_Celsius` (`°C`) | **Core PCA/Clustering** |
| 2 | `temperature_min` | $\min_h (T_h - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary / Composite |
| 3 | `temperature_max` | $\max_h (T_h - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary / Composite |
| 4 | `dewpoint_mean` | $\frac{1}{24}\sum_h (T_{d,h} - 273.15)$ | `degree_Celsius` (`°C`) | Auxiliary (`NetCDF` only) |
| 5 | `relative_humidity_mean` | $\frac{1}{24}\sum_h \text{clip}\!\left(100 \cdot \exp\!\left[\frac{17.67\,T_{d,h}^{(^\circ\text{C})}}{T_{d,h}^{(^\circ\text{C})}+243.5} - \frac{17.67\,T_h^{(^\circ\text{C})}}{T_h^{(^\circ\text{C})}+243.5}\right], 0, 100\right)$ | `percent` (`%`) | **Core PCA/Clustering** |
| 6 | `precipitation_total_mm` | $\sum_h (\text{tp}_h \times 1000.0)$ | `mm` (`mm/day`) | **Core PCA/Clustering** ($\ln(1+P)$) |
| 7 | `wind_speed_mean` | $\frac{1}{24}\sum_h \sqrt{u_{10,h}^2 + v_{10,h}^2}$ | `m s**-1` (`m/s`) | Auxiliary / Composite |
| 8 | `wind_u_mean` | $\frac{1}{24}\sum_h u_{10,h}$ | `m s**-1` (`m/s`) | **Core PCA/Clustering** |
| 9 | `wind_v_mean` | $\frac{1}{24}\sum_h v_{10,h}$ | `m s**-1` (`m/s`) | **Core PCA/Clustering** |
| 10 | `mean_sea_level_pressure_hpa` | $\frac{1}{24}\sum_h (\text{msl}_h / 100.0)$ | `hPa` | **Core PCA/Clustering** |
| 11 | `cloud_cover_mean` | $\frac{1}{24}\sum_h \text{tcc}_h$ | `[0, 1]` | Auxiliary / Composite |

Relative humidity ($RH$) uses the August–Roche–Magnus saturation vapour pressure approximation with fixed constants $a = 17.67$ and $b = 243.5$ (`compute_relative_humidity`, `preprocess_yearly.py:31–45`). Hourly $RH$ and scalar wind speed are computed prior to daily averaging rather than from daily means to preserve diurnal nonlinearity.

---

## 5. Quality Control and Physical Plausibility Checks

Automated validation checks exist in both [preprocess_yearly.py](../weather_regimes/preprocessing/preprocess_yearly.py#L194-L222) and the independent validator [validate_yearly.py](../weather_regimes/preprocessing/validate_yearly.py#L55-L148):

1. **Temporal Completeness:** Exact `24`-interval count per day for both instantaneous variables and `tp`, exact `365` (`366` in `2024`) continuous calendar dates per year, and zero duplicate timestamps.
2. **Coordinate Alignment:** `125` latitudes (`6.00°N` to `37.00°N`) and `121` longitudes (`68.00°E` to `98.00°E`), verified identical across years (`atol < 1e-5` in `feature_matrix.py`; `< 1e-6` in `validate_yearly.py`).
3. **Zero Missing / Non-Finite Values:** Arrays are pre-allocated as `np.nan` and asserted to contain `0` `NaN` and `0` `Inf` values across all `11` daily variables.
4. **Thermal Consistency:** $T_{\min}(t, y, x) \le T_{\text{mean}}(t, y, x) + 10^{-4}$ and $T_{\text{mean}}(t, y, x) \le T_{\max}(t, y, x) + 10^{-4}$.
5. **Wind Speed Consistency (Jensen's Inequality):** Daily mean scalar speed satisfies $\overline{ws} \ge \sqrt{\overline{u}_{10}^2 + \overline{v}_{10}^2} - 10^{-4}$ across all grid cells.
6. **Physical Bounds:** $P_{\text{daily}} \ge 0.0\text{ mm/day}$, $0.0\% \le RH \le 100.0\%$, $0.0 \le \text{cloud cover} \le 1.0$, and MSLP within `[850.0, 1060.0] hPa` (`preprocess_yearly.py`) / `[950.0, 1060.0] hPa` (`validate_yearly.py`).
7. **GRIB-to-NetCDF Precipitation Spot-Checks:** Sample dates (`YYYY-01-15`, `YYYY-07-15`, `YYYY-10-15`) cross-checked in `validate_yearly.py` against raw `24`-hour `tp × 1000` sums (`max diff < 1e-3 mm`).

---

## 6. Feature Selection and Temperature Collinearity Pruning

Including redundant representations of the same physical field inflates that variable's covariance eigenvalue and biases Euclidean cluster distances. Before assembling the feature matrix, `evaluate_temperature_redundancy()` in [feature_matrix.py](../weather_regimes/features/feature_matrix.py#L42-L66) evaluates pairwise Pearson correlations across all grid points and days (`temperature_mean`, `temperature_min`, `temperature_max`). Consistent with the empirical finding **`r > 0.992`** documented in [pca_report_2021_2025.txt](./pca_report_2021_2025.txt#L18-L22), `temperature_min` and `temperature_max` are excluded from the PCA feature matrix (`CORE_VARS`, `feature_matrix.py:25–32`), leaving **six core predictors**:

1. `temperature_mean`
2. `relative_humidity_mean`
3. `precipitation_total_mm` (log-transformed)
4. `wind_u_mean`
5. `wind_v_mean`
6. `mean_sea_level_pressure_hpa`

Each core predictor contributes $15,125$ grid features per day, yielding a $6 \times 15,125 = \mathbf{90,750}$-dimensional state vector per day (`(1826, 90750)` across the five-year record). Excluded thermal, wind-speed, and cloud-cover variables remain available in `AUX_VARS` (`10` variables total in physical composites, omitting `dewpoint_mean`).

---

## 7. Precipitation Transformation Using `log1p`

Daily precipitation over the Indian domain is zero-inflated during dry winter/pre-monsoon days and strongly right-skewed during intense convective monsoon events. Prior to anomaly calculation, `feature_matrix.py:210–213` applies an element-wise natural logarithmic shift:

$$\tilde{P}(t, y, x) = \ln\!\left(1 + P_{\text{daily}}(t, y, x)\right)$$

Because $P_{\text{daily}} \ge 0$, $\tilde{P}(t, y, x) = 0$ identically whenever $P_{\text{daily}} = 0$, while extreme rainfall tails are compressed smoothly so heavy convective rainfall spikes do not dominate covariance structure.

---

## 8. Approach A: Five-Year Temporal-Mean Anomalies

At every grid point $(y, x)$ and core variable $v \in \{1,\dots,6\}$, **Approach A** subtracts the stationary five-year (`2021–2025`, $N = 1,826$) temporal grand mean:

$$\overline{X}_v(y, x) = \frac{1}{N} \sum_{t=1}^{N} X_v(t, y, x), \qquad X'_{A, v}(t, y, x) = X_v(t, y, x) - \overline{X}_v(y, x)$$

- **Scientific Rationale:** Removing only the 5-year mean preserves both the large-scale seasonal cycle (planetary solar heating contrast, monsoon onset/active/withdrawal progression, winter continental anticyclone) and synoptic/interannual variability. It is designed to discover macro-scale **seasonal–synoptic circulation regimes** directly from meteorological fields without preset calendar boundaries.

---

## 9. Approach B: Five-Year Calendar-Month Climatological Anomalies

For **Approach B**, anomalies at every grid cell $(y, x)$ are computed relative to the five-year mean of the corresponding calendar month $m(t) \in \{1,\dots,12\}$ across `2021–2025`:

$$\overline{X}_{v, m}(y, x) = \frac{1}{N_m} \sum_{\{t : \text{month}(t) = m\}} X_v(t, y, x), \qquad X'_{B, v}(t, y, x) = X_v(t, y, x) - \overline{X}_{v, m(t)}(y, x)$$

- **Scientific Rationale:** Subtracting the monthly climatology removes the bulk of the annual orbital insolation cycle, isolating **sub-monthly / intra-seasonal synoptic departures** (e.g., active versus break monsoon anomalies, synoptic depressions, Western Disturbances, and transient temperature excursions). Neither Approach A nor Approach B is universally superior: they probe complementary frequency bands of atmospheric variability.

---

## 10. Domain-Wide Standardization Using `sigma_v`

Because the six core variables span incompatible physical units and numerical scales (`°C`, `%`, `ln(1+mm/day)`, `m/s`, `hPa`), each anomaly block $X'_v$ (`shape: 1826 × 125 × 121`) is standardized inside `assemble_matrix()` (`feature_matrix.py:253–262`) by a single scalar space-time standard deviation $\sigma_v$:

$$\sigma_v = \sqrt{\frac{1}{N \cdot N_{\text{lat}} \cdot N_{\text{lon}}} \sum_{t=1}^{N} \sum_{y=1}^{N_{\text{lat}}} \sum_{x=1}^{N_{\text{lon}}} \left(X'_v(t, y, x)\right)^2}, \qquad A_v(t, y, x) = \frac{X'_v(t, y, x)}{\sigma_v}$$

Using a domain-wide scalar $\sigma_v$ (rather than local grid-point $\sigma_v(y,x)$ standardization) makes every variable dimensionless with unit overall variance while preserving genuine spatial variance gradients (e.g., higher variability in continental/monsoon-trough regions than over equatorial oceans).

---

## 11. Exact Latitude Weighting: `sqrt(clip(cos(latitude), 0, 1))`

On a regular $0.25^\circ \times 0.25^\circ$ grid, meridian convergence shrinks grid-cell surface area toward higher latitudes in proportion to $\cos(\phi)$. In [feature_matrix.py](../weather_regimes/features/feature_matrix.py#L68-L80,L264), spatial area weights are computed via `compute_spatial_weights(lats)`:

$$w(\phi) = \sqrt{\text{clip}\!\left(\cos\!\left(\frac{\pi \phi}{180}\right),\, 0.0,\, 1.0\right)}$$

Across `6.00°N–37.00°N`, $w(\phi)$ varies monotonically from `0.997257` (`6.00°N`) to `0.893664` (`37.00°N`).

### Critical Implementation & Mathematical Distinction
1. **Applied Once Before PCA:** Inside `assemble_matrix()` (`feature_matrix.py:264`), standardized anomalies $A_v(t,y,x)$ are multiplied **once** by $w(\phi_y)$ broadcast across longitudes (`X_v = A_v * W_spatial`), flattened, concatenated to `float32` matrix `X` of shape `(1826, 90750)`, and saved directly into the `.npz` archives. Downstream PCA (`eof_pca.py`) and clustering (`multi_year_clustering.py`) do **not** apply any additional latitude weighting.
2. **Feature Amplitude vs. Variance and Squared Distance:** Multiplying stored **feature amplitudes** by $\sqrt{\cos(\phi)}$ guarantees that every quadratic metric—PCA covariance $(X^T X)_{jj} / N$, total variance, and clustering squared Euclidean distance—weights each cell linearly by physical area $\cos(\phi)$:
   $$d^2(t_1, t_2) = \sum_{v=1}^{6} \sum_{y=1}^{125} \sum_{x=1}^{121} \left(X_{v}(t_1, y, x) - X_{v}(t_2, y, x)\right)^2 = \sum_{v, y, x} \cos(\phi_y) \left(A_v(t_1, y, x) - A_v(t_2, y, x)\right)^2$$
   Multiplying features directly by $\cos(\phi)$ instead of $\sqrt{\cos(\phi)}$ would erroneously square the area factor to $\cos^2(\phi)$ and is **not** done anywhere in the pipeline. When reconstructing spatial EOF loading maps solely for visualization, `eof_pca.py:195` reverses the scaling (`(raw_block / W_spatial_safe) * scalers[var]`).

---

## 12. Randomized SVD PCA and Variance-Based Component Selection

Because $M = 90,750 \gg N = 1,826$, forming the $90,750 \times 90,750$ covariance matrix explicitly is computationally impractical. In [eof_pca.py](../weather_regimes/clustering/eof_pca.py#L28-L127), dimensionality reduction uses `sklearn.decomposition.PCA` with:

- `n_components = 75` retained modes in the archived model (`models/pca_models_and_scores_2021_2025.pkl`)
- `svd_solver = "randomized"`
- `random_state = 42`

Cumulative explained variance curves identify component cutoffs reaching target variance thresholds (`75%`, `80%`, `85%`) for downstream clustering. Retaining `75` components in the archive permits systematic scree diagnostics and North's Rule of Thumb ($\Delta \lambda_k = \lambda_k \sqrt{2 / N_{\text{eff}}}$, with synoptic decorrelation estimate $N_{\text{eff}} = N / 3.0 \approx 608.7$, [pca_report_2021_2025.txt](./pca_report_2021_2025.txt#L71-L80)) while clustering algorithms operate on smaller orthogonal PC subspaces (`5`, `8`, `12`, `21` PCs for Approach A; `20`, `36`, `53`, `75` PCs for Approach B) to avoid the curse of dimensionality in distance-based clustering.

---

## 13. Clustering Experiment Design and Algorithms

Implemented in [multi_year_clustering.py](../weather_regimes/clustering/multi_year_clustering.py#L164-L299), the systematic experiment grid evaluates **`192` distinct clustering configurations** on the full `1,826`-day PC score matrices (no representative subsampling was needed or used) with reproducible seed `random_state = 42`:

| Experimental Factor | Evaluated Levels | Count | Implementation Parameters |
|---|---|:---:|---|
| **Anomaly Approach** | `Approach_A`, `Approach_B` | `2` | Grand-mean vs. monthly-climatological anomalies |
| **PC Truncation** | Approach A: `5`, `8` (`~75%`), `12` (`~80%`), `21` (`~85%`)<br>Approach B: `20`, `36` (`~75%`), `53` (`~80%`), `75` (`~85%`) | `4` per approach | Leading `n_comp` columns `scores[:, :n_comp]` |
| **Clustering Algorithm** | `K-Means`, `GMM_diag`, `GMM_full`, `Agglomerative_Ward` | `4` | `KMeans(n_init=20)`, `GaussianMixture(covariance_type='diag', n_init=10)`, `GaussianMixture(covariance_type='full', n_init=10, reg_covar=1e-4)`, `AgglomerativeClustering(linkage='ward')` |
| **Cluster Count ($K$)** | `3, 4, 5, 6, 7, 8` | `6` | Full integer sweep across $K \in [3, 8]$ |
| **Total Configurations** | `2 × 4 × 4 × 6` | **`192`** | All evaluated on `N = 1,826` days |

---

## 14. Model-Selection Criteria and Physical Interpretability

Each of the `192` models is scored on three internal geometric indices, two external calendar-alignment benchmarks (against the four IMD seasons), cluster population balance, and temporal persistence:

1. **Internal Geometric Quality:**
   - **Silhouette Score** ($[-1, 1]$, higher indicates stronger cohesion vs. nearest-cluster separation).
   - **Davies–Bouldin Index (DBI)** ($\ge 0$, lower indicates lower within-cluster scatter relative to centroid separation).
   - **Calinski–Harabasz Index (CHI)** (higher indicates tighter within-cluster dispersion relative to between-cluster variance).
2. **External Calendar Benchmark:**
   - **Adjusted Rand Index (ARI)** and **Normalized Mutual Information (NMI)** comparing cluster labels against IMD calendar labels (`Winter JF`, `Pre-Monsoon MAM`, `Southwest Monsoon JJAS`, `Post-Monsoon OND`). In Approach A, higher ARI checks whether statistical regimes coherently recover known large-scale meteorological phases while allowing data-driven onset/retreat flexibility. In Approach B, near-zero ARI confirms removal of calendar seasonality.
3. **Physical Coherence & Parsimony:**
   - Avoids purely geometric optima that collapse physically opposite meteorological regimes (e.g., merging dry continental Winter with cyclonically active Post-Monsoon at $K=3$), requires non-degenerate cluster populations across every year (`2021–2025`), and requires coherent composite anomaly patterns across MSLP, temperature, precipitation, and 10 m winds.

---

## 15. Regime Interpretation and Temporal Persistence Calculations

For selected models, [multi_year_clustering.py](../weather_regimes/clustering/multi_year_clustering.py#L508-L580) computes physical composites directly from the five daily NetCDFs (`2021–2025`, `1,826` days) across `10` physical variables (`temperature_mean`, `temperature_min`, `temperature_max`, `relative_humidity_mean`, `precipitation_total_mm`, `wind_u_mean`, `wind_v_mean`, `wind_speed_mean`, `mean_sea_level_pressure_hpa`, `cloud_cover_mean`):

$$\overline{X}_{k, v}(y, x) = \frac{1}{|C_k|} \sum_{t \in C_k} X_v(t, y, x), \qquad \Delta X_{k, v}(y, x) = \overline{X}_{k, v}(y, x) - \overline{X}_{\text{5yr}, v}(y, x)$$

Contiguous **empirical spell durations** are measured inside `compute_regime_persistence()` (`multi_year_clustering.py:71–103`) by scanning the daily sequence $R_1, \dots, R_{1826}$ and recording the length $L_{k, m}$ (in consecutive days) of every uninterrupted run $m = 1,\dots,M_k$ in regime $k$. The per-regime mean duration is $\overline{L}_k = \frac{1}{M_k} \sum_{m=1}^{M_k} L_{k,m}$, and overall mean run duration across all spells is $\frac{\sum_k \sum_m L_{k,m}}{\sum_k M_k}$.

---

## 16. Transition Matrix Construction and Interpretation

Given the ordered daily sequence $(R_t)_{t=1}^{1826}$, daily transition counts $N_{i \to j}$ and row-normalized transition probabilities $T_{ij}$ are computed over all $N - 1 = 1,825$ adjacent day pairs:

$$N_{i \to j} = \sum_{t=1}^{1825} \mathbb{I}(R_t = i \land R_{t+1} = j), \qquad T_{ij} = \frac{N_{i \to j}}{\sum_{l=0}^{K-1} N_{i \to l}}$$

Diagonal entries $T_{ii}$ measure one-day regime self-persistence, while off-diagonal entries $T_{ij}$ ($i \neq j$) measure regime-switching frequencies. Under Approach A, high diagonal persistence and directional cycling reflect the slow orbital progression of solar heating and regional land–sea thermal gradients; therefore, transition statistics must be interpreted as descriptive climatological structure of the fitted partition rather than a standalone stochastic forecast model.

---

## 17. Reproducibility, Implementation Constraints, and Methodological Limitations

- **Reproducibility Controls:** Fixed `random_state = 42` for Randomized SVD, K-Means (`n_init=20`), and GMM (`n_init=10`); deterministic `AgglomerativeClustering(linkage="ward")`; immutable archive separation (`D:\ERA5_Raw_Archive\` for multi-gigabyte NetCDF/feature/clustering artifacts, `C:` for code and `56.3 MB` PCA archive); and overwrite-protected feature matrix generation (`--overwrite` guard).
- **Methodological Limitations:**
  1. **Reanalysis Synthesis:** ERA5 `0.25°` fields smooth station-scale extremes and complex topography.
  2. **Rectangular Box Domain:** Ocean and non-Indian land grid points participate in covariance and clustering distances alongside mainland India.
  3. **Five-Year Sampling Window:** `2021–2025` captures five annual cycles but cannot establish multi-decadal stationarity across long-period ENSO or Indian Ocean Dipole regimes.
  4. **Euclidean / Linear Subspace Assumptions:** PCA assumes linear orthogonal covariance modes, and K-Means assumes roughly spherical partitions in the `12`-PC subspace; continuous intra-seasonal weather variability (as exposed by Approach B) does not exhibit sharply separated density peaks.
  5. **No Forecasting Capability:** Classification is strictly retrospective and relies on full 5-year sample means (`Approach A`) and monthly climatologies (`Approach B`).
- **Downstream Web-Metadata Limitation (External to Scientific Pipeline):** All scientific preprocessing (`preprocess_yearly.py`), feature engineering, PCA, clustering, and physical composite archives compute and store temperatures in degrees Celsius (`°C`). Downstream web-layer metadata (`backend/app/core/config.py` and `frontend/src/utils/regimes.js`) currently mislabels temperature units as `"K"`; this presentation defect does not affect any scientific calculations or clustering assignments.
