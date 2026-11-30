# SIH26069 — Reproducibility Checklist

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Organization:** Ministry of Earth Sciences (MoES), Government of India  
**Scientific Scope (Final Executed System):** Five-year ERA5 atmospheric reanalysis (`2021-01-01` to `2025-12-31`, `1,826` days, `0.25°` rectangular grid `125 × 121 = 15,125` cells, not an India land mask)  

> **Status Legend Used Throughout This Checklist:**  
> - **Reported Verified (Phases 9B / 10D / 11A.1):** Already executed and reported on the host project workspace (not re-executed during Phase 11E).  
> - **Future Operator Check:** Verification an operator must execute when reproducing or auditing on a new/clean machine.  
> - **Not Independently Verified (Phases 11A–11D):** Explicitly flagged gaps that were not independently re-executed/re-hashed.

---

## 1. Project Identity and Scientific Scope
- [x] **Reported Verified:** Project ID `SIH26069`, random seed `42` (`configs/project_config.yaml`).
- [x] **Reported Verified:** Final executed dataset covers `2021–2025` (`1,826` daily samples including leap day `2024-02-29`). Historical `2024` pilot (`366` days) and earlier `2015–2024` 10-year acquisition plan are separated cleanly.
- [ ] **Future Operator Check:** Confirm working inside canonical repository root `<PROJECT_ROOT>` (`git rev-parse --show-toplevel` resolves cleanly to `Weather_Regime_Discovery`).

## 2. Operating Environment and Software Versions
Observed versions differ from declared minimums/specifications across files:

| Component | Declared Minimum / Spec in Repo | Observed Runtime Version (Host Audit) |
|---|---|---|
| **Python** | No version bound in `requirements.txt` (`docs/workflow.md` notes `3.12.4`) | `Python 3.12.4` (Windows) |
| **Core Scientific Python** | Root `requirements.txt` (unpinned names only; omits `pyyaml`, `psutil`, `cdsapi`) | `numpy 2.5.4`, `pandas 3.1.1`, `scipy 1.18.1`, `scikit-learn 1.9.1`, `xarray 2026.9.0`, `cfgrib 0.9.15.1`, `eccodes 2.50.0`, `netcdf4 1.7.5.1.post1`, `matplotlib 3.11.2`, `seaborn 0.13.2`, `pyyaml 6.0.3`, `psutil 7.2.2`, `cdsapi 0.7.7` |
| **Backend & Test Python** | **`backend/requirements.txt` does NOT exist** (no pinned web requirements file) | `fastapi 0.165.0`, `uvicorn 0.55.0`, `pydantic 2.14.4`, `starlette 1.10.0`, `httpx 0.28.1`, `anyio 4.16.0`, `pytest 9.2.0` |
| **Node.js & npm** | `frontend/README.md` declares `Node.js 18+`, `npm 11+` | `Node v26.13.1`, `npm 11.20.0` |
| **Frontend Packages** | `frontend/package.json` semver ranges (`^`); exact pins in `frontend/package-lock.json` | `react ^19.3.1`, `react-dom ^19.3.1`, `react-router-dom ^7.18.7`, `@tanstack/react-query ^5.108.4`, `recharts ^3.11.2`, `lucide-react ^1.83.0`, `axios ^1.21.1`, `vite ^8.4.0`, `oxlint ^1.94.0` |

- [ ] **Future Operator Check (Clean Machine — Not Tested in Phases 10–11):** Verify `.\venv\Scripts\python.exe` and `node -v` / `npm -v` exist on target host; install missing backend Python packages explicitly if rebuilding `venv` from root `requirements.txt`.

## 3. Required External ERA5 Archive Layout
- [x] **Reported Verified (Host `D:\ERA5_Raw_Archive\`):** External archive mounted outside Git repository (`~14.5 GB+` total).
- [ ] **Future Operator Check:** Confirm Drive `D:` (or configured path) contains:
  - `D:\ERA5_Raw_Archive\era5_india_hourly_{2021..2025}.grib`
  - `D:\ERA5_Raw_Archive\processed\era5_india_daily_{2021..2025}.nc`
  - `D:\ERA5_Raw_Archive\processed\features\feature_matrix_{annual,monthly}_anom_2021_2025.npz`
  - `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\` (`assignments/`, `metrics/`, `models/`, `composites/`, `figures/`)

## 4. CDS Access Prerequisites (Only Needed If Re-Downloading Raw GRIBs)
- [ ] **Future Operator Check:** Skip this step if reproducing from existing NetCDF/feature/model artifacts or running the web app only.
- [ ] **Future Operator Check:** For fresh downloads only, accept the ERA5 CDS license on your Copernicus account and configure `%USERPROFILE%\.cdsapirc` (Windows) / `~/.cdsapirc` (Linux/macOS) with your personal CDS URL and access token (never commit tokens into the repository).

## 5. Configuration Validation
- [x] **Reported Verified:** `configs/project_config.yaml` (`SIH26069`, `random_seed: 42`) and `configs/dataset_config.yaml` (`6–37°N, 68–98°E`, `0.25°`, `125×121`) align with `weather_regimes/core/config.py` and `backend/app/core/config.py`.
- [ ] **Future Operator Check:** Run `.\venv\Scripts\python.exe -c "from weather_regimes.core.config import resolve_processed_nc; print(resolve_processed_nc(2025))"` to verify working-directory-independent archive resolution.

## 6. Raw GRIB Availability and Integrity Checks
- [x] **Reported Verified (File Sizes Only):** `era5_india_hourly_{2021..2025}.grib` present on `D:\ERA5_Raw_Archive\` (`1.86–1.87 GB` each).
- [ ] **Not Independently Verified (Phases 11A–11D):** Raw hourly GRIB internal message headers and `reports/archive_manifests/download_manifest.json` SHA-256 checksums for `2021–2025` were **not** independently re-hashed during Phases 11A–11D (manifest records `verified/passed` status for `2021–2025` and `pending` for `2015–2020`).
- [ ] **Future Operator Check:** To audit raw GRIBs explicitly, run `.\venv\Scripts\python.exe -m weather_regimes.ingestion.verify_grib --grib D:\ERA5_Raw_Archive\era5_india_hourly_2021.grib --year 2021` (repeat for `2022–2025`).

## 7. Processed NetCDF Availability and Validation
- [x] **Reported Verified:** All five yearly NetCDF4 files (`era5_india_daily_{2021..2025}.nc`, `145.6–146.5 MB` each) inspected directly: total `1,826` days, `125×121` coordinates (`6–37°N`, `68–98°E`), and all `11` derived daily variables (temperatures in `degree_Celsius`).
- [ ] **Future Operator Check:** Run `.\venv\Scripts\python.exe -m weather_regimes.preprocessing.validate_yearly --year <YEAR>` for full per-year 8-point physical and GRIB cross-check assertions.

## 8. Feature Matrix and Metadata Checks
- [x] **Reported Verified (Phase 11A.1):** Both compressed `float32` matrices on `D:\ERA5_Raw_Archive\processed\features\` inspected directly:
  - `feature_matrix_annual_anom_2021_2025.npz` (`603,288,813` bytes, `X` shape `(1826, 90750)`)
  - `feature_matrix_monthly_anom_2021_2025.npz` (`609,378,824` bytes, `X` shape `(1826, 90750)`)
- [x] **Reported Verified (Phase 11A.1):** Exact spatial amplitude weighting `w(φ) = sqrt(clip(cos(φ), 0, 1))` verified bitwise (`max_abs_diff = 0.00e+00`) inside saved `X` and `w_lat_1d`, applied once after domain-wide `sigma_v` standardization.

## 9. PCA Artifact Checks
- [x] **Reported Verified:** `models/pca_models_and_scores_2021_2025.pkl` (`56,292,875` bytes) verified: `scores_annual` `(1826, 75)`, `scores_monthly` `(1826, 75)`; Approach A `EOF1 = 54.90%` (`80.28%` at `12` PCs); Approach B `EOF1 = 16.68%` (`80.14%` at `53` PCs, `84.12%` at `75` PCs); scree/EOF PNGs present in `reports/pca_2021_2025/`.
- [ ] **Future Operator Check:** Verify `models/pca_models_and_scores_2021_2025.pkl` exists locally on `C:` (not tracked in Git due to `.gitignore`).

## 10. Clustering Artifact and Assignment Checks
- [x] **Reported Verified (Phase 9B & 11A):** `cluster_assignments_2021_2025.csv` (`203,192` bytes, `1826×40`, `2021-01-01..2025-12-31`), `multi_year_clustering_metrics_summary.csv` (`124,282` bytes, `192×25`, `192/192` `status == 'OK'`), `all_fitted_clustering_models_2021_2025.pkl` (`8,533,403` bytes), `4` physical composite `.npz` files (`35` keys, `10` variables each), and `8` PNG figures verified on `D:\ERA5_Raw_Archive\processed\clustering_2021_2025\`.
- [ ] **Not Independently Verified (Phases 11A–11D):** Full numerical min/max temperature bounds were inspected on `physical_composites_Approach_A_KMeans_K4.npz` (key structure verified on all 4), and not every individual row among the `192` experiment rows outside the audited configurations was manually audited.

## 11. Backend Startup and Health Checks
- [x] **Reported Verified (Phase 10D):** `GET /api/health` returned `200 OK` (`status: "healthy"`, all 6 `data_artifacts` flags `true`), and `backend/tests/verify_live.py` exited `0`.
- [ ] **Future Operator Check:** Start FastAPI via `.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000` and verify `http://127.0.0.1:8000/api/health` and `http://127.0.0.1:8000/docs`.

## 12. Frontend Build and Route Checks
- [x] **Reported Verified (Phase 10D):** `npm run lint` (`0` errors, `25` non-blocking warnings), `npm run build` (`vite build` exit code `0`, `dist/` generated), and headless Chrome CDP inspection of `npm run preview` (`0` console/JS/log/network errors, all 6 routes loaded live API data, desktop `1440×900` & mobile `390×844` zero horizontal overflow).
- [ ] **Future Operator Check:** Inside `frontend/`, run `npm ci`, `npm run build`, and `npm run dev` (or `npm run preview`) with backend running, then inspect `http://localhost:5173`.

## 13. Scientific and Backend Test Execution
- [x] **Reported Verified (Phase 10D — Not Re-run in Phases 11A–11E):**
  - `.\venv\Scripts\python.exe -m pytest backend/tests -v --tb=short` → **`65 passed`**, `1` Starlette warning (`6.90s`).
  - `.\venv\Scripts\python.exe -m pytest tests -v --tb=short` → **`48 passed, 26 subtests passed`** (`14.20s`).
- [ ] **Future Operator Check:** Re-run `.\venv\Scripts\python.exe -m pytest backend/tests tests -v` on target environment.

## 14. Expected Output Artifacts and Key Dimensions Summary
- NetCDFs (`5` files): `(365/366, 125, 121)` × `11` vars -> `1,826` total days.
- Feature matrices (`2` files): `(1826, 90750)` `float32`.
- PCA archive: `scores_annual` & `scores_monthly` `(1826, 75)`.
- Primary model (`Approach_A_80pct_12_PCs_K-Means_K4`): Silhouette `0.3310`, ARI `0.5937`, counts `[232, 716, 537, 341]`, mean persistence `95.08%`, `0` Winter ↔ SW Monsoon transitions.
- Composite NPZs (`4` files): `125 × 121` arrays across `10` variables (`abs_`, `anom_`, `mean_`).

## 15. Known Limitations and Open Defects
- [ ] **Open Defect (Unmodified):** Physical composite temperature arrays are in `°C`, while `backend/app/core/config.py` (`VARIABLE_UNITS`), `frontend/src/utils/regimes.js` (`VARIABLE_META`), and `backend/tests/test_endpoints.py:270` label them `"K"`, causing `/api/regimes/{id}/composites` and the `Interactive Weather Map` legend to display `"K"` alongside Celsius extrema.
- [ ] **Scope Notes:** ERA5 is `0.25°` reanalysis (not station observations), rectangular grid (not India land mask), retrospective analysis (not operational forecasting), Approach B (`Silhouette 0.0628`) is exploratory only, and legacy `README.md`/`docs/` still reference the `2024` pilot / `2015–2024` plan.

## 16. Final Reproducibility Sign-Off
- [ ] **Clean-Machine Reproduction:** Not yet tested end-to-end on a separate clean host without pre-populated `venv/` and `D:\ERA5_Raw_Archive\`.
- [ ] **Operator Sign-Off:** Target machine has verified `venv/`, `frontend/node_modules/`, mounted `D:\ERA5_Raw_Archive\`, `models/pca_models_and_scores_2021_2025.pkl`, passing `pytest backend/tests tests`, passing `npm run build`, and healthy `http://127.0.0.1:8000/api/health`.
