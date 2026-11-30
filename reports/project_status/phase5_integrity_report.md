# Phase 5 Data Integrity & Repository Safety Report

**Project:** Weather Regime Discovery in a National Big Data Archive  
**Problem ID:** SIH26069 (Smart India Hackathon 2026)  
**Organization:** Ministry of Earth Sciences (MoES)  
**Date:** 2026-11-27  
**Scope:** Cryptographic Hash Auditing, External Archive Safety, Wrapper Mechanics & Git Isolation

---

## 1. Authoritative Datasets Checksum Verification

All multi-gigabyte raw GRIB datasets and daily processed NetCDFs were cryptographically verified using SHA-256 against their established authoritative baselines:

| Asset Description | Authoritative Location | File Size (Bytes) | Established SHA-256 Baseline | Verified Post-Restructure SHA-256 | Integrity Status |
| :--- | :--- | :-: | :--- | :--- | :---: |
| **2023 Raw Hourly GRIB** | `D:\ERA5_Raw_Archive\era5_india_hourly_2023.grib` | $1,861,552,560$ | `c59c859b083bca5d192e133a00b93a9d...` | `c59c859b083bca5d192e133a00b93a9d...` | **100% BITWISE MATCH** |
| **2024 Raw Hourly GRIB** | `D:\ERA5_Raw_Archive\era5_india_hourly_2024.grib` | $1,866,652,704$ | `0b8338f21eedc1092253f853af25e443...` | `0b8338f21eedc1092253f853af25e443...` | **100% BITWISE MATCH** |
| **2023 Processed Daily NetCDF**| `D:\ERA5_Raw_Archive\processed\era5_india_daily_2023.nc` | $146,352,433$ | `563dde8b5fd8cd16e52069ee9921736f...` | `563dde8b5fd8cd16e52069ee9921736f...` | **100% BITWISE MATCH** |
| **2024 Processed Daily NetCDF**| `D:\ERA5_Raw_Archive\processed\era5_india_daily_2024.nc` | $145,644,444$ | `74218950d93e992c43b2ddfa9934b263...` | `74218950d93e992c43b2ddfa9934b263...` | **100% BITWISE MATCH** |
| **2024 Offline Backup (Drive C:)**| `data/processed/era5_india_daily_2024.nc` | $145,644,444$ | `74218950d93e992c43b2ddfa9934b263...` | `74218950d93e992c43b2ddfa9934b263...` | **100% BITWISE MATCH** |

*Verification Verdict*: External archive on Drive `D:` and the redundant offline copy on Drive `C:` were completely untouched, read-only, and match expected hashes bit-for-bit.

---

## 2. 63-File Inventory & Subdirectory Organization Audit

- **Unchanged Files (32 assets)**: All 25 figures in `outputs/`, `daily_data_sample.csv`, `models/pca_models_and_scores.pkl` ($110.8\text{ MB}$), both `.npz` feature matrices ($252.9\text{ MB}$ and $253.5\text{ MB}$), `requirements.txt`, and `README.md` matched their Phase 2 baseline hashes with 100% identity.
- **Moved Reports (13 text files)**: All 13 original technical reports moved into categorized subfolders (`reports/data_quality/`, `reports/preprocessing/`, `reports/exploratory_analysis/`, `reports/clustering/`, `reports/project_status/`) matched their original baseline hashes with 100% identity.
- **Preserved Script Backups (16 files)**: All 16 original legacy scripts were backed up to `src/.legacy_backup/` prior to wrapper deployment and match their baseline hashes with 100% identity.
- **Updated Assets (2 files)**: `.gitignore` and `reports/project_status/download_manifest.json` were intentionally updated to support `.gitkeep` markers and 10-year tracking respectively; baseline hashes were safely archived.

---

## 3. Backward-Compatibility Wrapper Execution Suite

All 16 compatibility wrappers in `src/` were executed via subprocesses in the project virtual environment (`venv\Scripts\python.exe`):

1. **`--help` Invocation**: All 16 wrappers cleanly imported their corresponding modular target in `weather_regimes/`, displayed command help, and exited with code `0`.
2. **Invalid Argument Rejection**: All 16 wrappers rejected unexpected CLI arguments (`--unsupported-dummy-arg`) with exit code `2` and emitted `error: unrecognized arguments`.
3. **Deprecation Warnings**: All 16 wrappers properly emitted a `DeprecationWarning` informing callers of the new module path.

---

## 4. Repository & Environmental Safety Audit

| Safety Check | Target Location | Verification Method | Result |
| :--- | :--- | :--- | :---: |
| **Project-Only Git Boundary** | `Weather_Regime_Discovery` | `git rev-parse --show-toplevel` returned strictly `C:/Users/.../Weather_Regime_Discovery` | **ISOLATED** |
| **Desktop Git Protection** | `C:\Users\kodavalisravya\OneDrive\Desktop\.git` | Desktop repository untouched; project Git ignores parent | **PROTECTED** |
| **No Automated Git Commits** | `Weather_Regime_Discovery` | `git status` shows clean untracked scaffolding; zero commits made | **UNCOMMITTED** |
| **Sibling Snapshot Integrity** | `C:\Users\kodavalisravya\OneDrive\Desktop\U.SL_Dataset` | Verified directory exists and contains zero Phase 3/4 files | **UNTOUCHED** |
| **Virtual Environment Protection** | `...\Weather_Regime_Discovery\venv` | Zero packages installed, uninstalled, or upgraded | **PRESERVED** |
| **External Archive Drive D:** | `D:\ERA5_Raw_Archive` | Read-only mode verified; free space intact (~312.87 GB) | **UNTOUCHED** |
