# Weather Regime Discovery in a National Big Data Archive

**Smart India Hackathon 2026 — Problem ID: SIH26069**  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Geographic Scope:** Indian Subcontinent ($6^\circ\text{N}–37^\circ\text{N}, 68^\circ\text{E}–98^\circ\text{E}$)  
**Primary Dataset:** ECMWF ERA5 Hourly Reanalysis on Single Levels ($0.25^\circ \times 0.25^\circ$)  
**Study Horizon:** 10 Continuous Years (2015–2024 inclusive)

---

## 1. Executive Summary

This repository provides an end-to-end, reproducible, research-grade meteorological machine learning pipeline designed to automatically discover and characterize recurrent weather regimes over India from multi-decadal atmospheric reanalysis archives. 

Atmospheric circulation over the Indian subcontinent exhibits distinct multi-scale variability, from synoptic convective episodes and Western Disturbances to the planetary-scale seasonal reversal of the Indian Summer Monsoon. Traditional classification systems rely primarily on fixed astronomical calendar dates (e.g., IMD standard seasons). This system applies unsupervised machine learning directly to multi-variate, area-weighted atmospheric state vectors, objectively identifying persistent synoptic patterns, intra-seasonal transitions, and climate regime shifts.

### Key Capabilities
- **Automated Historical Archive Acquisition**: Robust CDS API client supporting chunked downloads, retry loops with exponential backoff, and cryptographic integrity audits.
- **Physical Preprocessing Engine**: Chunked NetCDF4 processing converting hourly GRIB reanalysis into CF-compliant daily aggregations with thermodynamic conversions (August–Roche–Magnus relative humidity, vector wind speeds, daily precipitation accumulation).
- **Spatial Area Weighting**: Rigorous $\sqrt{\cos(\phi)}$ latitudinal cell area weighting preventing high-latitude over-representation in EOF/PCA and clustering distances.
- **Dimensionality Reduction**: Multi-variable Empirical Orthogonal Function (EOF/PCA) decomposition retaining leading modes of synoptic variance evaluated via North's Rule of Thumb.
- **Unsupervised Regime Discovery**: Grid search across $K$-Means, Gaussian Mixture Models (GMM), and Agglomerative Hierarchical clustering, benchmarked against an operational calendar-season baseline.
- **Multi-Year Independent Validation**: 8-point physical sanity checks, cross-year dimensional consistency, and automated manifest tracking across the 2015–2024 decadal study.

---

## 2. Repository Layout & Architecture

The project is structured into a modular Python package (`weather_regimes/`), backward-compatibility command wrappers (`src/`), structured technical reports (`reports/`), and configuration files (`configs/`).

```
Weather_Regime_Discovery/
├── README.md                                 # Master project documentation (this file)
├── requirements.txt                          # Verified Python 3.12 dependencies
├── .gitignore                                # Excludes virtual environments and large binary datasets
│
├── configs/                                  # Centralized System Configurations
│   ├── project_config.yaml                   # Canonical roots, logging levels, random seeds
│   └── dataset_config.yaml                   # D: archive paths, grid bbox, variables, feature definitions
│
├── weather_regimes/                          # Canonical Modular Python Package
│   ├── __init__.py                           # Package metadata (__version__ = "1.0.0")
│   ├── core/                                 # Foundation & Configuration Loader
│   │   ├── __init__.py
│   │   └── config.py                         # Pathlib-based zero-side-effect anchor loader
│   ├── ingestion/                            # Data Acquisition & Verification
│   │   ├── __init__.py
│   │   ├── download_era5.py                  # CDS API yearly downloader (strict CLI)
│   │   ├── check_storage.py                  # Disk capacity & readiness verifier (strict CLI)
│   │   ├── inspect_data.py                   # GRIB header & coordinate inspector (strict CLI)
│   │   └── verify_grib.py                    # GRIB physical diagnostic spot-checker (strict CLI)
│   ├── preprocessing/                        # Preprocessing & Physical Validation
│   │   ├── __init__.py
│   │   ├── preprocess_yearly.py              # Yearly GRIB to NetCDF chunked engine (strict CLI)
│   │   ├── preprocess_2024.py                # 2024 pilot baseline pipeline (strict CLI)
│   │   ├── validate_yearly.py                # Multi-point physical validation auditor (strict CLI)
│   │   ├── audit_pipeline.py                 # Pipeline code & threshold auditor (strict CLI)
│   │   └── quality_check.py                  # Bounds & missing data auditor (strict CLI)
│   ├── analysis/                             # Exploratory Data Analysis
│   │   ├── __init__.py
│   │   └── eda.py                            # Spatial composites & climatology trends (strict CLI)
│   ├── features/                             # Feature Engineering & Anomalies
│   │   ├── __init__.py
│   │   └── feature_matrix.py                 # Sqrt(cos) weighted multi-variate anomaly matrices
│   └── clustering/                           # Machine Learning & Regime Discovery
│       ├── __init__.py
│       ├── eof_pca.py                        # EOF/PCA decomposition & scree analysis (strict CLI)
│       ├── cluster_models.py                 # KMeans, GMM, & Ward clustering experiments (strict CLI)
│       ├── season_baseline.py                # IMD calendar-season benchmark & contingency (strict CLI)
│       ├── interpret_regimes.py              # Meteorological profiling & centroid exemplars (strict CLI)
│       └── audit_regimes.py                  # Task 5 scientific regime discovery auditor (strict CLI)
│
├── src/                                      # Backward-Compatibility CLI Wrappers
│   ├── .legacy_backup/                       # Bitwise original script archive
│   ├── download_era5_yearly.py               # Wrapper -> weather_regimes.ingestion.download_era5
│   ├── check_storage.py                      # Wrapper -> weather_regimes.ingestion.check_storage
│   ├── inspect_data.py                       # Wrapper -> weather_regimes.ingestion.inspect_data
│   ├── verify_grib_scientific.py             # Wrapper -> weather_regimes.ingestion.verify_grib
│   ├── preprocess.py                         # Wrapper -> weather_regimes.preprocessing.preprocess_2024
│   ├── preprocess_yearly.py                  # Wrapper -> weather_regimes.preprocessing.preprocess_yearly
│   ├── validate_yearly_data.py               # Wrapper -> weather_regimes.preprocessing.validate_yearly
│   ├── audit_preprocessing.py                # Wrapper -> weather_regimes.preprocessing.audit_pipeline
│   ├── quality_check.py                      # Wrapper -> weather_regimes.preprocessing.quality_check
│   ├── eda.py                                # Wrapper -> weather_regimes.analysis.eda
│   ├── feature_engineering.py                # Wrapper -> weather_regimes.features.feature_matrix
│   ├── perform_eof_pca.py                    # Wrapper -> weather_regimes.clustering.eof_pca
│   ├── regime_clustering.py                  # Wrapper -> weather_regimes.clustering.cluster_models
│   ├── compare_season_baseline.py            # Wrapper -> weather_regimes.clustering.season_baseline
│   ├── interpret_regimes.py                  # Wrapper -> weather_regimes.clustering.interpret_regimes
│   └── audit_task5.py                        # Wrapper -> weather_regimes.clustering.audit_regimes
│
├── data/                                     # Data References & Intermediate Caches
│   ├── raw/                                  # Scaffolding marker (.gitkeep)
│   └── processed/                            # Local intermediate feature matrices & offline backup
│       ├── era5_india_daily_2024.nc          # Redundant offline backup (145.6 MB)
│       ├── feature_matrix_annual_anom.npz    # Annual anomaly matrix (252.9 MB)
│       └── feature_matrix_monthly_anom.npz   # Monthly anomaly matrix (253.5 MB)
│
├── models/                                   # Model Artifacts
│   └── pca_models_and_scores.pkl             # Fitted PCA transformers & PC score arrays (110.8 MB)
│
├── outputs/                                  # Visualizations & Result Tables
│   ├── daily_data_sample.csv                 # Daily tabular sample
│   ├── eda/                                  # 7 Exploratory analysis figures (PNG)
│   └── regime_discovery/                     # 18 Clustering & EOF diagnostic figures (PNG)
│
├── reports/                                  # Structured Technical Documentation
│   ├── data_quality/                         # GRIB inspections & quality reports
│   ├── preprocessing/                        # Preprocessing technical & audit reports
│   ├── exploratory_analysis/                 # EDA summary reports
│   ├── clustering/                           # PCA, clustering & baseline reports
│   └── project_status/                       # Authoritative 10-year download manifest & storage reports
│
└── docs/                                     # Detailed Research & Architecture Documentation
    ├── architecture.md                       # Data flow and system architecture
    ├── data_dictionary.md                    # Variables, daily features, units, and physical bounds
    ├── methodology.md                        # Math derivations: RH, sqrt(cos), PCA, KMeans, Baseline
    └── workflow.md                           # End-to-end execution guide & reproduction protocol
```

---

## 3. Authoritative Storage Architecture

Due to the volume of 10 years of hourly atmospheric reanalysis data (~1.86 GB per year raw GRIB; ~146 MB per year processed daily NetCDF), raw and processed historical archives reside on a dedicated high-capacity storage volume:

- **Authoritative Archive Root**: `D:\ERA5_Raw_Archive`
- **Authoritative Daily NetCDF Root**: `D:\ERA5_Raw_Archive\processed`
- **Redundant Offline Backup**: `data/processed/era5_india_daily_2024.nc` ($145,644,444\text{ bytes}$) is preserved on Drive `C:` as a redundant backup.
- **Git Repository Boundary**: Large binary files (`*.grib`, `*.nc`, `*.npz`, `*.pkl`) are strictly excluded via `.gitignore` to maintain repository speed and reproducibility.

---

## 4. Quickstart & Installation

### Prerequisites
- Windows 10/11 x64 or Linux x86_64
- Python 3.12 (CPython)
- Copernicus Climate Data Store (CDS) API key configured at `~/.cdsapirc`

### Setup Virtual Environment
```bash
# Clone or navigate to the repository root
cd Weather_Regime_Discovery

# Activate the existing virtual environment (or create a new one)
venv\Scripts\activate       # On Windows
# source venv/bin/activate  # On Linux/macOS

# Install dependencies
pip install -r requirements.txt
```

### Configuration Verification
Verify that paths and external archive access resolve cleanly:
```bash
python -c "from weather_regimes.core.config import get_archive_path; print(get_archive_path(2023, processed=True))"
```

---

## 5. End-to-End Pipeline Execution

All pipeline stages can be executed either via the modern modular package syntax or using the backward-compatibility wrappers in `src/`.

### Stage 1: Data Ingestion & GRIB Diagnostic Verification
```bash
# Verify disk storage and network readiness
python -m weather_regimes.ingestion.check_storage
# or: python src/check_storage.py

# Download historical ERA5 GRIB for a specific year (e.g. 2022)
python -m weather_regimes.ingestion.download_era5 --year 2022 --execute

# Perform scientific GRIB diagnostics (spot-checking forecast step accumulation)
python -m weather_regimes.ingestion.verify_grib --grib D:\ERA5_Raw_Archive\era5_india_hourly_2023.grib --year 2023
```

### Stage 2: Chunked Preprocessing & Physical Validation
```bash
# Preprocess hourly GRIB into daily NetCDF with physical conversions
python -m weather_regimes.preprocessing.preprocess_yearly --year 2023

# Run multi-point independent physical validation & cross-year audit
python -m weather_regimes.preprocessing.validate_yearly --year 2023 --compare-with 2024
```

### Stage 3: Exploratory Data Analysis & Climatology
```bash
# Generate seasonal spatial composites, correlation matrices, and distribution figures
python -m weather_regimes.analysis.eda
```

### Stage 4: Feature Engineering & Anomaly Matrix Construction
```bash
# Generate sqrt(cos) weighted annual and monthly anomaly feature matrices (.npz)
python -m weather_regimes.features.feature_matrix
```

### Stage 5: EOF/PCA Decomposition & Regime Clustering
```bash
# Perform multi-variate EOF decomposition and scree analysis
python -m weather_regimes.clustering.eof_pca

# Run clustering grid search across KMeans, GMM, and Agglomerative Ward models
python -m weather_regimes.clustering.cluster_models

# Benchmark discovered regimes against the IMD 4-season calendar baseline
python -m weather_regimes.clustering.season_baseline

# Generate meteorological profiles, exemplar centroid days, and spatial anomaly maps
python -m weather_regimes.clustering.interpret_regimes
```

---

## 6. Pilot Findings & Scientific Compromises (2024 Pilot)

The 2024 single-year pilot established the foundational baseline for Indian weather regimes:
1. **Temperature Redundancy Pruning**: Daily $T_{\text{mean}}$, $T_{\text{min}}$, and $T_{\text{max}}$ exhibit extreme collinearity ($r > 0.992$). To prevent thermal variables from artificially overwhelming atmospheric dynamics in covariance calculations, only $T_{\text{mean}}$ is retained in the core predictor vector, while $T_{\text{min}}$ and $T_{\text{max}}$ are retained for diagnostic profiling.
2. **Precipitation Skewness Normalization**: Total daily precipitation is heavily zero-inflated and right-skewed; applying $\ln(1 + \text{precipitation})$ normalizes extreme convective tails prior to standardization.
3. **Leading EOF Modes**: In Approach A (Annual Anomaly), EOF1 accounts for **56.17%** of the variance (the planetary monsoon vs. winter dipole), and EOF2 accounts for **9.61%** (pre-monsoon thermal setup). Leading 4 modes explain **73.20%** of total variance.
4. **$K=4$ Operational Pilot Compromise**: K-Means ($K=4$) trained on the leading 5 PCs ($75.08\%$ cumulative variance) of Annual Anomaly was selected as the **primary pilot model**:
   - Silhouette Score: **0.4137** (higher than $K=5$: 0.4046)
   - Davies–Bouldin Index: **0.9624**
   - Calinski–Harabasz Index: **427.72**
   - Calendar Baseline Alignment: Adjusted Rand Index (ARI) = **0.5878**, Normalized Mutual Information (NMI) = **0.5963** against IMD seasons.
   - Truncation Stability: Mean ARI = **0.9886** across 5, 9, 15, and 20 PCs.
5. **Multi-Year Caveat**: $K=4$ is documented strictly as the **operational compromise for the single-year 2024 pilot**, not as a universally proven optimum. Interannual variability, monsoon breaks, and Western Disturbances across the 2015–2024 decadal archive will require reassessing whether $K=4$, $K=5$, or another cluster count is scientifically optimal.

---

## 7. Comprehensive Research Documentation

For detailed scientific and technical specifications, refer to the documents in the `docs/` folder:
- **[System Architecture](docs/architecture.md)**: Modular design, data flow diagrams, wrapper mechanics, and configuration loader.
- **[Data Dictionary](docs/data_dictionary.md)**: 7 input variables, 11 daily physical features, units, coordinate bounds, and quality thresholds.
- **[Scientific Methodology](docs/methodology.md)**: Mathematical derivations of August–Roche–Magnus RH, $\sqrt{\cos(\phi)}$ area-weighting proof, EOF/PCA, North's rule of thumb, clustering mathematics, and reanalysis limitations.
- **[Workflow & Reproduction Guide](docs/workflow.md)**: Step-by-step reproduction instructions, CDS API setup, 10-year acquisition plan, and manifest tracking.

---

## 8. License & Attribution

- **Dataset**: ECMWF ERA5 Hourly Reanalysis is provided by the Copernicus Climate Change Service (C3S) under the Copernicus License.
- **Project**: Developed for the Smart India Hackathon 2026 (SIH26069), Ministry of Earth Sciences (MoES), Government of India.
