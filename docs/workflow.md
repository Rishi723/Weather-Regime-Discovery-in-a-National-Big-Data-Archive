# Workflow & Reproduction Guide

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)

---

## 1. System Requirements & Environment Setup

### 1.1 Python Virtual Environment
The pipeline is validated on Python 3.12.4 x64 on Windows. All dependencies are pinned in `requirements.txt`.

```bash
# Navigate to the canonical repository root
cd C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery

# Activate the dedicated virtual environment
venv\Scripts\activate

# Verify python and scientific package availability
python -c "import xarray, cfgrib, eccodes, sklearn, yaml; print('All core scientific libraries loaded successfully!')"
```

### 1.2 Copernicus Climate Data Store (CDS) Credentials
To download historical reanalysis data, a valid CDS API key must be placed at:
- Windows: `C:\Users\<username>\.cdsapirc`
- Linux/macOS: `~/.cdsapirc`

Format of `.cdsapirc`:
```ini
url: https://cds.climate.copernicus.eu/api
key: <YOUR-PERSONAL-ACCESS-TOKEN>
```
*Note*: The ERA5 dataset license must be accepted in your CDS web account prior to initiating API calls.

---

## 2. Configuration Management

Paths and domain parameters are managed centrally in the `configs/` directory:

1. **`configs/project_config.yaml`**:
   - `paths.canonical_root`: `C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery`
   - `project.random_seed`: `42` (ensures identical PCA signs and KMeans centroid initializations).
2. **`configs/dataset_config.yaml`**:
   - `era5.archive_root`: `D:\ERA5_Raw_Archive`
   - `era5.processed_root`: `D:\ERA5_Raw_Archive\processed`
   - `domain`: Bounding box coordinates ($37.0^\circ\text{N}, 6.0^\circ\text{N}, 68.0^\circ\text{E}, 98.0^\circ\text{E}$) and resolution ($0.25^\circ$).

---

## 3. The 10-Year Historical Acquisition Plan (2015–2024)

### 3.1 Archive Status & Study Horizon
The study covers 10 continuous years (2015–2024 inclusive):
- **2024 (Validated Pilot)**: Downloaded and preprocessed. Primary copy on Drive `D:`, offline backup on Drive `C:`.
- **2023 (Historical Acquisition)**: Downloaded and preprocessed on Drive `D:`. Independent physical validation passed.
- **2015–2022 (Pending Acquisition)**: Tracked independently in `reports/project_status/download_manifest.json`.

### 3.2 Sequential Yearly Execution Protocol
For each pending year $Y \in [2015, 2022]$:
1. **Pre-Flight Disk Audit**: Confirm Drive `D:` has $> 50\text{ GB}$ free space:
   ```bash
   python -m weather_regimes.ingestion.check_storage
   ```
2. **Download Hourly GRIB**:
   ```bash
   python -m weather_regimes.ingestion.download_era5 --year <Y> --execute
   ```
3. **Diagnostic GRIB Audit**: Spot-check precipitation intervals and dimensions:
   ```bash
   python -m weather_regimes.ingestion.verify_grib --grib D:\ERA5_Raw_Archive\era5_india_hourly_<Y>.grib --year <Y>
   ```
4. **Chunked Preprocessing**: Generate daily NetCDF on Drive `D:`:
   ```bash
   python -m weather_regimes.preprocessing.preprocess_yearly --year <Y>
   ```
5. **Independent 8-Point Physical Validation**:
   ```bash
   python -m weather_regimes.preprocessing.validate_yearly --year <Y> --compare-with 2024
   ```
   *Note*: `validate_yearly.py` automatically updates `download_manifest.json` with the file size, SHA-256 hash, and validation timestamp upon passing.

---

## 4. End-to-End Command Reference

All commands support both the canonical modular package syntax and the backward-compatibility wrappers in `src/`.

### Ingestion Commands
| Task | Modular Package Command | Legacy Wrapper Command |
| :--- | :--- | :--- |
| Check Storage & Network | `python -m weather_regimes.ingestion.check_storage` | `python src/check_storage.py` |
| Inspect GRIB Header | `python -m weather_regimes.ingestion.inspect_data` | `python src/inspect_data.py` |
| Download ERA5 Year | `python -m weather_regimes.ingestion.download_era5 --year 2022 --execute` | `python src/download_era5_yearly.py --year 2022 --execute` |
| Verify GRIB Physics | `python -m weather_regimes.ingestion.verify_grib --grib <path> --year 2023` | `python src/verify_grib_scientific.py --grib <path> --year 2023` |

### Preprocessing & Validation Commands
| Task | Modular Package Command | Legacy Wrapper Command |
| :--- | :--- | :--- |
| Preprocess GRIB to NetCDF | `python -m weather_regimes.preprocessing.preprocess_yearly --year 2023` | `python src/preprocess_yearly.py --year 2023` |
| Validate Yearly NetCDF | `python -m weather_regimes.preprocessing.validate_yearly --year 2023 --compare-with 2024` | `python src/validate_yearly_data.py --year 2023 --compare-with 2024` |
| Quality Bounds Check | `python -m weather_regimes.preprocessing.quality_check` | `python src/quality_check.py` |
| Audit Preprocessing Code | `python -m weather_regimes.preprocessing.audit_pipeline` | `python src/audit_preprocessing.py` |

### Analysis, Features & Machine Learning Commands
| Task | Modular Package Command | Legacy Wrapper Command |
| :--- | :--- | :--- |
| Exploratory Data Analysis | `python -m weather_regimes.analysis.eda` | `python src/eda.py` |
| Feature Matrix Generation | `python -m weather_regimes.features.feature_matrix` | `python src/feature_engineering.py` |
| EOF / PCA Decomposition | `python -m weather_regimes.clustering.eof_pca` | `python src/perform_eof_pca.py` |
| Regime Clustering Search | `python -m weather_regimes.clustering.cluster_models` | `python src/regime_clustering.py` |
| Calendar Baseline Benchmark | `python -m weather_regimes.clustering.season_baseline` | `python src/compare_season_baseline.py` |
| Regime Profiling & Exemplars | `python -m weather_regimes.clustering.interpret_regimes` | `python src/interpret_regimes.py` |
| Audit Task 5 ML Outputs | `python -m weather_regimes.clustering.audit_regimes` | `python src/audit_task5.py` |

---

## 5. Artifact Verification & Manifest Structure

The single authoritative status manifest is stored at:
`reports/project_status/download_manifest.json`

It maintains individual records for every year from 2015 to 2024:
```json
{
  "years": {
    "2023": {
      "year": 2023,
      "download_status": "verified",
      "raw_file_path": "D:\\ERA5_Raw_Archive\\era5_india_hourly_2023.grib",
      "raw_file_size_bytes": 1861552560,
      "raw_sha256": "c59c859b083bca5d192e133a00b93a9d05d34a03a89fc98914fe319e6a54fff8",
      "processing_status": "verified",
      "processed_file_path": "D:\\ERA5_Raw_Archive\\processed\\era5_india_daily_2023.nc",
      "processed_file_size_bytes": 146352433,
      "processed_sha256": "563dde8b5fd8cd16e52069ee9921736f547a7f40a613e3d7e43808cd6bff5c70",
      "validation_status": "passed",
      "timestamps": {
        "downloaded_at": "2026-11-27T20:20:15+05:30",
        "processed_at": "2026-11-27T22:36:45+05:30",
        "validated_at": "2026-11-27T22:48:51+05:30",
        "last_checked": "2026-11-27T23:35:00+05:30"
      }
    }
  }
}
```

---

## 6. Scientific Reproduction Checklist

To reproduce the 2024 pilot figures and metrics from scratch:
1. Ensure `D:\ERA5_Raw_Archive\processed\era5_india_daily_2024.nc` is present.
2. Run `python -m weather_regimes.features.feature_matrix` to generate `.npz` feature matrices.
3. Run `python -m weather_regimes.clustering.eof_pca` to generate PCA models and scree plots.
4. Run `python -m weather_regimes.clustering.cluster_models` to produce clustering metric comparisons.
5. Run `python -m weather_regimes.clustering.season_baseline` to produce the IMD contingency matrix.
6. Run `python -m weather_regimes.clustering.interpret_regimes` to generate regime radar profiles.
7. Verify outputs match the metrics reported in `reports/clustering/regime_discovery_report.txt`.
