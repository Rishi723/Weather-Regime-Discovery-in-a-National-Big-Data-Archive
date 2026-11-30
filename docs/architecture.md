# System Architecture & Modular Design

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)

---

## 1. High-Level Architecture Overview

The system is designed as a decoupled, reproducible, research-grade pipeline structured into distinct functional layers:
1. **Storage & Ingestion Layer**: Interacts with the Copernicus Climate Data Store (CDS API) and manages multi-gigabyte raw GRIB datasets on external archive storage (`D:\ERA5_Raw_Archive`).
2. **Physical Preprocessing Layer**: Performs CF-compliant chunked temporal aggregation, thermodynamic feature derivations, and multi-point quality audits.
3. **Feature Engineering Layer**: Executes spatial area weighting ($\sqrt{\cos(\phi)}$), collinearity filtering, skewness normalization, and multi-variate anomaly standardization.
4. **Statistical Decomposition Layer**: Executes Empirical Orthogonal Function (EOF/PCA) decomposition with scree variance cutoff analysis.
5. **Clustering & Discovery Layer**: Executes unsupervised clustering algorithms ($K$-Means, GMM, Agglomerative Hierarchical), benchmarks against the operational IMD calendar baseline, and computes meteorological regime profiles.
6. **Interface & Backward-Compatibility Layer**: Centralized YAML configuration and lightweight CLI wrappers in `src/` ensuring existing script invocations continue to work seamlessly.

```
                              ┌────────────────────────────────────────┐
                              │  Copernicus Climate Data Store (CDS)  │
                              └───────────────────┬────────────────────┘
                                                  │ (Hourly GRIB Download)
                                                  ▼
┌──────────────────────────────────────────────────────────────────────────────────────────────────┐
│ AUTHORITATIVE EXTERNAL ARCHIVE (D:\ERA5_Raw_Archive)                                            │
│  ├── era5_india_hourly_2023.grib (1.86 GB)       ├── processed\era5_india_daily_2023.nc (146 MB) │
│  └── era5_india_hourly_2024.grib (1.87 GB)       └── processed\era5_india_daily_2024.nc (145 MB) │
└─────────────────────────────────▲───────────────────────────────▲────────────────────────────────┘
                                  │ (Raw Stream)                  │ (Processed Daily NetCDF)
                                  │                               │
┌─────────────────────────────────┴───────────────────────────────┴────────────────────────────────┐
│ CANONICAL PYTHON REPOSITORY (C:\Users\...\Weather_Regime_Discovery)                              │
│                                                                                                  │
│  configs/                                                                                        │
│   ├── project_config.yaml         <── Canonical roots, random seeds, logging                     │
│   └── dataset_config.yaml         <── Bounding box, raw variables, daily feature definitions     │
│                                                                                                  │
│  weather_regimes/ (Canonical Modular Package)                                                    │
│   ├── core/                       <── Zero-side-effect config loader (pathlib anchored)          │
│   ├── ingestion/                  <── CDS API downloader, storage verification, GRIB inspector   │
│   ├── preprocessing/              <── Chunked NetCDF generator, physical validator, audit        │
│   ├── analysis/                   <── Exploratory analysis, climatology trends, spatial plots    │
│   ├── features/                   <── Sqrt(cos) area-weighting, log1p(P), annual/monthly anom    │
│   └── clustering/                 <── EOF/PCA decomposition, KMeans/GMM/Ward, IMD baseline       │
│                                                                                                  │
│  src/ (Backward-Compatibility Wrappers)                                                          │
│   ├── download_era5_yearly.py     ──> weather_regimes.ingestion.download_era5                    │
│   ├── preprocess_yearly.py        ──> weather_regimes.preprocessing.preprocess_yearly            │
│   ├── validate_yearly_data.py     ──> weather_regimes.preprocessing.validate_yearly              │
│   └── ... (all 16 wrappers forwarding sys.argv[1:] with strict argparse validation)              │
│                                                                                                  │
│  data/processed/                                                                                 │
│   ├── era5_india_daily_2024.nc    <── Redundant offline backup (145.6 MB, bitwise verified)      │
│   ├── feature_matrix_annual_anom.npz (252.9 MB)                                                  │
│   └── feature_matrix_monthly_anom.npz (253.5 MB)                                                 │
│                                                                                                  │
│  models/                                                                                         │
│   └── pca_models_and_scores.pkl   <── Fitted PCA models & leading PC score matrices (110.8 MB)   │
│                                                                                                  │
│  outputs/ & reports/                                                                             │
│   ├── eda/ & regime_discovery/    <── 25 Publication-quality figures & cluster assignments CSV  │
│   └── project_status/             <── download_manifest.json (authoritative 10-year tracking)   │
└──────────────────────────────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Package Responsibilities

### `weather_regimes.core`
- **`config.py`**: Zero-side-effect configuration manager. Uses `Path(__file__).resolve().parents[2]` to anchor all paths relative to the canonical project repository root. Reads `configs/project_config.yaml` and `configs/dataset_config.yaml`. Never creates directories or modifies files upon import. Exposes an explicit `ensure_directory(path)` function for executing commands.

### `weather_regimes.ingestion`
- **`download_era5.py`**: Automated Copernicus CDS API client supporting batch downloads of hourly single-level GRIB data. Implements exponential backoff retry loops, directory validation, dry-run modes, and automatic metadata manifest updates.
- **`check_storage.py`**: Pre-download storage and system capacity auditor. Verifies free disk space on Drive `D:` against a minimum safety margin (50 GB).
- **`inspect_data.py`**: Structural GRIB inspector. Reads message headers, spatial coordinates, step accumulation rules, and verifies presence of all 7 target variables.
- **`verify_grib.py`**: Diagnostic spot-checker. Verifies time dimension flattening, ordering preservation, and step accumulation consistency across calendar boundaries.

### `weather_regimes.preprocessing`
- **`preprocess_yearly.py`**: Main yearly aggregation engine. Processes multi-gigabyte GRIB reanalysis in monthly memory chunks, computing:
  - 24-hour mean, min, max temperature ($T - 273.15$ in $^\circ\text{C}$).
  - 24-hour mean dewpoint ($T_d - 273.15$ in $^\circ\text{C}$).
  - 24-hour mean relative humidity via August–Roche–Magnus formulation with $[0, 100]\%$ clamping.
  - Daily precipitation accumulation summed across exactly 24 UTC intervals ($tp \times 1000.0\text{ mm}$).
  - Mean vector wind speed ($\sqrt{u_{10}^2 + v_{10}^2}$) and mean directional components ($u_{10}, v_{10}$).
  - Mean sea level pressure ($msl / 100.0\text{ hPa}$) and mean cloud cover fraction ($[0, 1]$).
- **`preprocess_2024.py`**: Legacy reference implementation used to process the 2024 pilot.
- **`validate_yearly.py`**: Independent post-processing validator. Performs an 8-point physical check (timestamp continuity, coordinate alignment, zero NaNs/Infs, $T_{\text{min}} \le T_{\text{mean}} \le T_{\text{max}}$, wind consistency, GRIB precipitation spot-checks, and cross-year dimensional consistency).
- **`audit_pipeline.py`**: Automated code and threshold integrity auditor.
- **`quality_check.py`**: Missing data and physical bound auditor.

### `weather_regimes.analysis`
- **`eda.py`**: Generates publication-quality exploratory data visualizations:
  - Feature correlation heatmaps.
  - Annual and monthly climatological trends.
  - Seasonal spatial composites (Winter, Pre-Monsoon, Monsoon, Post-Monsoon) for temperature, precipitation, pressure, and winds.
  - Extreme weather event spatial distribution maps.
  - Feature skewness and probability density plots.

### `weather_regimes.features`
- **`feature_matrix.py`**: Core feature engineering engine:
  - Evaluates temperature redundancy ($r > 0.992$) and prunes $T_{\text{min}}, T_{\text{max}}$ from the core vector.
  - Applies $\ln(1 + \text{precipitation})$ to normalize convective skewness.
  - Computes spatial grid-point temporal mean anomalies for **Approach A (Annual Mean Baseline)** and **Approach B (Monthly Climatological Baseline)**.
  - Scales each variable anomaly by its domain-wide standard deviation $\sigma_v$.
  - Applies latitudinal area weighting using $\sqrt{\cos(\phi)}$.
  - Flattens spatial grid ($125 \times 121 = 15,125$) and concatenates across all 6 core variables into $(N_{\text{days}}, 90750)$ feature matrices.

### `weather_regimes.clustering`
- **`eof_pca.py`**: Empirical Orthogonal Function decomposition. Computes leading EOF modes, scree variance curves, North's rule of thumb sampling errors, and spatial loading pattern maps.
- **`cluster_models.py`**: Unsupervised clustering experiment engine. Evaluates $K$-Means, GMM, and Agglomerative (Ward) across $K \in [3, 8]$ and multiple PC truncation targets. Computes Silhouette, Davies–Bouldin, and Calinski–Harabasz scores.
- **`season_baseline.py`**: IMD 4-season calendar benchmark. Constructs contingency matrices, computes Adjusted Rand Index (ARI) and Normalized Mutual Information (NMI).
- **`interpret_regimes.py`**: Regime interpretation engine. Generates meteorological radar profiles, transition probability matrices, duration histograms, and identifies mathematical centroid exemplar days.
- **`audit_regimes.py`**: Audits Task 5 clustering outputs and validates regime stability.

---

## 3. Backward-Compatibility Wrapper Mechanics

To allow existing commands and scripts to function without modification, the 16 original script entry points in `src/` are maintained as lightweight wrappers:

1. **Path Resolution**: Each wrapper dynamically locates `PROJECT_ROOT` and inserts it at the top of `sys.path`.
2. **Deprecation Notice**: Emits a standard Python `DeprecationWarning` directing the user to the new modular package location.
3. **Transparent Execution**: Forwards all incoming arguments `sys.argv[1:]` directly to the modular module's `main(args)` function.
4. **Strict Argument Validation**: All underlying modules use `argparse.ArgumentParser` configured with `allow_abbrev=False`. Unsupported arguments are rejected immediately with exit code `2`.
5. **Exit Code Propagation**: Propagates the integer return code (`sys.exit(main(sys.argv[1:]))`) to ensure automated build scripts detect failures.

---

## 4. Git Isolation Strategy

The host environment has an accidental version control root on the Windows Desktop (`C:\Users\kodavalisravya\OneDrive\Desktop\.git`).

To prevent any cross-contamination or unintended staging:
1. **Isolated Repository**: Git was initialized strictly within `Weather_Regime_Discovery`. Running `git rev-parse --show-toplevel` within the project returns `C:/Users/kodavalisravya/OneDrive/Desktop/U.S.L/Weather_Regime_Discovery`.
2. **Untouched Desktop Git**: `Desktop\.git` is completely untouched.
3. **No Automatic Commits**: Zero automated commits or staging were executed.
4. **Strict `.gitignore`**:
   - Explicitly un-ignores directory markers: `!.gitkeep`, `!data/raw/.gitkeep`, `!data/processed/.gitkeep`, `!models/.gitkeep`.
   - Excludes all multi-gigabyte binaries: `*.grib`, `*.grib2`, `*.nc`, `*.npz`, `*.idx`, `models/*.pkl`.
   - Excludes local runtime environments: `venv/`, `.venv/`, `__pycache__/`.
   - Excludes legacy backup archives: `src/.legacy_backup/`.
