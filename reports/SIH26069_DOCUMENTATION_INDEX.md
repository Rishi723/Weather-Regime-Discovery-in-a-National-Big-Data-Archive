# SIH26069 Documentation Index

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Scope:** Five-year ERA5 reanalysis weather regime discovery system (`2021-01-01` to `2025-12-31`, `1,826` days, `0.25° × 0.25°` Indian domain grid) and full-stack scientific exploration application.

Use this index to navigate the final SIH26069 technical documentation suite and supporting verification reports.

---

## Quick Navigation by Audience

- **Judges, Reviewers & Project Leads:** Start with [`SIH26069_final_technical_report.md`](./SIH26069_final_technical_report.md) -> [`SIH26069_results_and_validation.md`](./SIH26069_results_and_validation.md).
- **Climate / ML Scientists:** Read [`SIH26069_scientific_methodology.md`](./SIH26069_scientific_methodology.md) -> [`SIH26069_results_and_validation.md`](./SIH26069_results_and_validation.md) -> [`SIH26069_data_provenance.md`](./SIH26069_data_provenance.md).
- **Software & Full-Stack Engineers:** Read [`SIH26069_system_architecture.md`](./SIH26069_system_architecture.md) -> [`SIH26069_api_architecture.md`](./SIH26069_api_architecture.md) -> [`SIH26069_data_processing_workflow.md`](./SIH26069_data_processing_workflow.md).
- **Operators & Reproducibility Auditors:** Read [`SIH26069_setup_and_execution_guide.md`](./SIH26069_setup_and_execution_guide.md) -> [`SIH26069_reproducibility_checklist.md`](./SIH26069_reproducibility_checklist.md) -> [`phase11f_documentation_quality_audit.md`](./phase11f_documentation_quality_audit.md).

---

## Core Documentation Suite (Phases 11B–11E)

### 1. Executive & Overview
| Document | Purpose | Recommended Reading Order |
|---|---|---:|
| [`SIH26069_final_technical_report.md`](./SIH26069_final_technical_report.md) | Authoritative end-to-end technical report covering project scope (`2021–2025` vs. legacy `2024` pilot & `2015–2024` blueprint), preprocessing, PCA, 192-run clustering evaluation, 4 discovered regimes, backend/frontend stack, validation summary, limitations, and known `°C`/`"K"` unit defect. | 1 |

### 2. Scientific Methodology, Results & Data Provenance
| Document | Purpose | Recommended Reading Order |
|---|---|---:|
| [`SIH26069_scientific_methodology.md`](./SIH26069_scientific_methodology.md) | Mathematical and algorithmic specification: ERA5 derivation equations (`-273.15` Kelvin-to-Celsius, Magnus RH, `log1p`), collinearity filtering (`r > 0.992`), scalar `sigma_v` standardization, single `sqrt(cos(latitude))` weighting vs. `cos(latitude)` covariance contribution, PCA (`75` PCs), clustering grid, and transition metrics. | 2 |
| [`SIH26069_results_and_validation.md`](./SIH26069_results_and_validation.md) | Empirical results and validation findings: Approach A vs. B variance spectra, primary model `Approach_A_80pct_12_PCs_K-Means_K4` metrics (`Silhouette 0.3310`, `ARI 0.5937`, `NMI 0.6190`), 4-regime climatology (`1,825` transitions, `95.08%` persistence, `151`-day 2022 monsoon run), test suite results, and disclosure gaps. | 3 |
| [`SIH26069_data_provenance.md`](./SIH26069_data_provenance.md) | End-to-end data lineage from external `D:\ERA5_Raw_Archive\` GRIB files (`7` variables) through daily NetCDF files (`11` variables, `°C`), feature matrices (`(1826, 90750)`), PCA/clustering artifacts, and 4-regime composites (`10` variables, `°C`), including manifest and checksum verification status. | 4 |

### 3. System, Pipeline & API Architecture
| Document | Purpose | Recommended Reading Order |
|---|---|---:|
| [`SIH26069_system_architecture.md`](./SIH26069_system_architecture.md) | High-level software architecture: separation of offline scientific pipeline vs. online read-only FastAPI `DataCache` + React/Vite SPA, storage boundaries, security posture, error handling, and unit-label caveat. | 5 |
| [`SIH26069_data_processing_workflow.md`](./SIH26069_data_processing_workflow.md) | Step-by-step 15-stage modular CLI workflow (`ingest` -> `preprocess` -> `features` -> `pca` -> `clustering` -> `visualization/composites` -> `DataCache` serving), artifact couplings, and runtime/overwrite boundaries. | 6 |
| [`SIH26069_api_architecture.md`](./SIH26069_api_architecture.md) | Complete REST API contract for all 12 FastAPI `GET` routes, parameter bounds, HTTP error semantics, static figure serving (`/api/figures/...`), React Query frontend integration (`frontend/src/services/api.js`), and the `temperature_unit: "K"` payload defect. | 7 |

### 4. Setup, Operations & Reproducibility
| Document | Purpose | Recommended Reading Order |
|---|---|---:|
| [`SIH26069_setup_and_execution_guide.md`](./SIH26069_setup_and_execution_guide.md) | Windows PowerShell setup and execution instructions for inspecting existing outputs, launching FastAPI (`127.0.0.1:8000`) and Vite (`5173`/`4173`), running tests/lint/build, troubleshooting common PowerShell/missing-dependency issues, and warnings against unintended data overwrites. | 8 |
| [`SIH26069_reproducibility_checklist.md`](./SIH26069_reproducibility_checklist.md) | Pre-run and post-run checklist explicitly separating reported verified artifacts/tests, future operator verification steps, and unverified items (missing `backend/requirements.txt`, unpinned root `requirements.txt`, unverified raw GRIB SHA-256, untested clean-machine install). | 9 |

---

## Supporting Audit & Verification Reports

| Report | Role |
|---|---|
| [`phase11f_documentation_quality_audit.md`](./phase11f_documentation_quality_audit.md) | Final Phase 11F quality audit of all nine SIH26069 documentation files (consistency matrix, link/Mermaid check, severity-grouped findings, and recommended corrections queue). |
| [`phase11a1_scientific_discrepancy_verification.md`](./phase11a1_scientific_discrepancy_verification.md) | Source-code verification resolving single `sqrt(clip(cos(latitude), 0, 1))` amplitude weighting (`cos(latitude)` in covariance) and confirming `°C` internal units vs. `"K"` web metadata. |
| [`phase9b_independent_scientific_audit.md`](./phase9b_independent_scientific_audit.md) | Independent scientific audit verifying PCA/clustering metrics, regime transition statistics, and `48 + 26` scientific test passes. |
| [`phase10b_backend_completion.md`](./phase10b_backend_completion.md) | Backend completion evidence (`12` routes, `65` backend tests). |
| [`phase10c_frontend_completion.md`](./phase10c_frontend_completion.md) | Frontend completion evidence (`6` pages, React/Vite/Tailwind/Recharts/TanStack Query). |
