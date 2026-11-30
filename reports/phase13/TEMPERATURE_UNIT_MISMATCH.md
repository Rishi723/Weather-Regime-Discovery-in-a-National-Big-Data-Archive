# Deferred Scientific Metadata Defect: Temperature Unit Mismatch (`°C` vs. `"K"`)

**Phase:** Phase 13 — Unslop Design Refinement (`SIH26069`)  
**Status:** **DEFERRED — Explicitly Excluded from Phase 13 UI Refinement**  
**Priority:** High (requires coordinated backend, test, and frontend verification before resolution)

---

## 1. Summary of the Discrepancy

During Phases 9B, 11A.1, and 13 audits, an unresolved pre-existing discrepancy was documented between the **stored numerical values** of surface temperature variables and the **unit metadata strings** reported by the web backend and frontend UI:

- **Stored Numerical Arrays (`°C`):** Daily NetCDF4 archives (`era5_india_daily_{2021..2025}.nc`) and derived 4-regime physical composite `.npz` files (`physical_composites_*.npz`) compute and store `temperature_mean`, `temperature_min`, and `temperature_max` in **degrees Celsius (`°C`)** after subtracting `273.15` from raw ERA5 Kelvin values in the preprocessing stage.
- **API & UI Metadata (`"K"`):** Both the FastAPI backend configuration and frontend variable metadata map declare and serve `"K"` as the unit string for those variables, causing `/api/regimes/{regime_id}/composites` and the Interactive Weather Map legend to label Celsius temperatures (e.g., `-26.3` to `36.0`) as Kelvin (`K`).

---

## 2. Affected Files & Exact Locations

| Component | File & Location | Current State |
|---|---|---|
| **Scientific Preprocessing** | `weather_regimes/preprocessing/preprocess_yearly.py` | Converts `t2m` / `d2m` from Kelvin to degrees Celsius (`- 273.15`). |
| **Composite Generation** | `weather_regimes/clustering/multi_year_clustering.py` | Streams daily NetCDFs (`°C`) into `physical_composites_*.npz` without reconverting to Kelvin. |
| **Backend Config Metadata** | `backend/app/core/config.py:105-110` (`VARIABLE_UNITS`) | Sets `"temperature_mean": "K"`, `"temperature_min": "K"`, `"temperature_max": "K"`, `"dewpoint_mean": "K"`. |
| **Backend Automated Test** | `backend/tests/test_endpoints.py:270` (`test_composite_has_units`) | Asserts `data["variables"]["temperature_mean"]["unit"] == "K"`. |
| **Frontend Variable Metadata** | `frontend/src/utils/regimes.js:59-63` (`VARIABLE_META`) | Declares `unit: 'K'` for `temperature_mean`, `temperature_min`, `temperature_max`. |

---

## 3. Why Deferred in Phase 13

Phase 13 is strictly scoped to **visual, typographic, layout, accessibility, and frontend code-hygiene refinement** without modifying backend API contracts, scientific pipeline assumptions, or backend test assertions. Changing `"K"` to `"°C"` in the frontend alone would contradict `backend/app/core/config.py` and the live `/api/regimes/{id}/composites` payload unit field; changing the backend config alone would break `backend/tests/test_endpoints.py:270`.

Therefore, in accordance with Phase 13 rules:
- Stored composite arrays were **not** altered.
- No temperature conversion math (`+ 273.15`) was added.
- Backend `VARIABLE_UNITS` and `test_endpoints.py` were **not** edited.
- Frontend `VARIABLE_META` temperature labels were **not** altered.

---

## 4. Required Coordinated Verification & Recommendation

Before resolving this defect in a dedicated follow-up scientific/backend maintenance change:
1. Directly inspect `physical_composites_Approach_A_KMeans_K4.npz` (`abs_temperature_mean`, `abs_temperature_min`, `abs_temperature_max`, `anom_temperature_*`) and `era5_india_daily_{2021..2025}.nc` to confirm numerical ranges across all four composites sit in `°C` (approximate domain range `-30` to `+45`).
2. Update `VARIABLE_UNITS` in `backend/app/core/config.py` (`"°C"` for `temperature_*` and `dewpoint_mean`).
3. Update `backend/tests/test_endpoints.py:270` to assert `"°C"`.
4. Update `VARIABLE_META` in `frontend/src/utils/regimes.js` (`unit: '°C'`).
5. Re-run `pytest backend/tests tests`, rebuild the frontend, and visually verify the `MapPage` legend and `/api/regimes/{id}/composites` JSON response.
