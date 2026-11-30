# Phase 13 — Scientific Integrity Verification (`SIH26069`)

**Scope:** Confirm that Phase 13 frontend UI refinements introduced **zero changes** to scientific code, backend endpoints, stored datasets, model files, regime definitions, regime colors, or numerical values displayed in charts and tables.

---

## 1. Protected Files & Backend Logic Audit

The following directories and scientific files remain **unmodified** throughout Phase 13:
- `weather_regimes/` (preprocessing, feature engineering, EOF/PCA, clustering, interpretation)
- `backend/` (`main.py`, `core/config.py`, `core/data_loader.py`, `routers/`, `schemas/`, `tests/`)
- `tests/` (scientific and pipeline regression suite)
- `configs/` (`project_config.yaml`, `dataset_config.yaml`)
- `models/` and `D:\ERA5_Raw_Archive\`
- `frontend/src/services/api.js` and `frontend/src/utils/regimes.js` (zero edits made to `REGIME_META`, `VARIABLE_META`, `IMD_SEASONS`, or API URLs)

---

## 2. Live DOM Baseline vs. Refined Scientific Value Comparison

Automated CDP inspection against the live backend (`127.0.0.1:8000`) verified identical scientific metrics before and after Phase 13 refinement:

| Metric / Entity | Baseline Value | Post-Refinement Verified DOM Output | Status |
|---|---|---|---|
| **Study Period & Days** | `2021–2025`, `1,826` days | `2021–2025`, `1,826 days` | Exact match |
| **Domain & Grid** | `6°N–37°N · 68°E–98°E`, `0.25°`, `125 × 121` | `India`, `6°N–37°N · 68°E–98°E`, `0.25°`, `125 × 121` | Exact match |
| **Primary Model ID** | `Approach_A_80pct_12_PCs_K-Means_K4` | `Approach_A_80pct_12_PCs_K-Means_K4` | Exact match |
| **PCA Variance & Cutoffs** | Approach A `12 PCs` (`80.28%`, `EOF1 = 54.9%`); Approach B `53 PCs` (`80.14%`, `EOF1 = 16.7%`) | `12 PCs`, `80.28%`, `54.9%`; `53 PCs`, `80.14%`, `16.7%` | Exact match |
| **Clustering Metrics** | Silhouette `0.3310`, DBI `1.2488`, CHI `1389.1`, ARI `0.5937` | `0.3310`, `1.2488`, `1389.1`, `0.5937` (formatted `0.3310` consistently across top & bottom strips) | Exact match |
| **Regime Counts & Shares** | Post-Monsoon `232` (`12.7%`), SW Monsoon `716` (`39.2%`), Winter `537` (`29.4%`), Pre-Monsoon `341` (`18.7%`) | `232` (`12.7%`), `716` (`39.2%`), `537` (`29.4%`), `341` (`18.7%`) | Exact match |
| **Transition Statistics** | `1,825` transitions; persistence `91.8%`, `98.2%`, `95.9%`, `94.4%`; `0` Winter↔SW Monsoon; mean duration `24.7 d` | `1,825`, `91.8%`, `98.2%`, `95.9%`, `94.4%`, `0` confirmed, `24.7 d` / `24.7 days` | Exact match |
| **Map Grid Shape & Hover Value** | `125 × 121` (`[121, 125]` canvas width × height), Winter `temperature_mean` absolute in Celsius stored with `"K"` metadata | Canvas `[121, 125]`; `21.50°N, 83.00°E → 21.98 K` | Exact match |
| **Seasonal ARI Qualification** | Not ground-truth accuracy; Approach B marked exploratory | Explicitly stated in `Performance.jsx` (`Agreement vs IMD calendar seasons`, Approach B exploratory qualification preserved) | Preserved |

---

## 3. Deferred Temperature Unit Mismatch Confirmation

As mandated by Section 7.3, `frontend/src/utils/regimes.js` (`unit: 'K'`), `backend/app/core/config.py` (`"K"`), and `backend/tests/test_endpoints.py:270` remain unchanged. Interactive CDP verification confirmed `/map` still displays `"K"` alongside raw composite values (e.g., `21.98 K`), documented separately in [`TEMPERATURE_UNIT_MISMATCH.md`](./TEMPERATURE_UNIT_MISMATCH.md).
