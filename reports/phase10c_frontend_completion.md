# Phase 10C — Frontend Completion Report (SIH26069)

**Project:** Weather Regime Discovery in a National Big Data Archive (SIH26069 · MoES)  
**Frontend Location:** `C:\Users\kodavalisravya\OneDrive\Desktop\U.S.L\Weather_Regime_Discovery\frontend`  
**Status:** Build & API integration complete; live Chrome DevTools inspection blocked (Chrome remote debugging not active)

---

## 1. Files Created & Updated

| File | Purpose |
|------|---------|
| `frontend/package.json` | Dependencies & Vite scripts |
| `frontend/package-lock.json` | Locked dependency tree (97 packages, 0 vulnerabilities) |
| `frontend/vite.config.js` | Vite configuration with `/api` proxy to `http://127.0.0.1:8000` |
| `frontend/index.html` | HTML entry point with Inter & IBM Plex Mono fonts |
| `frontend/.env.example` | Environment variable template (`VITE_API_BASE_URL`) |
| `frontend/README.md` | Frontend setup, dev server, and build documentation |
| `frontend/src/main.jsx` | React root with `@tanstack/react-query` `QueryClientProvider` |
| `frontend/src/App.jsx` | `BrowserRouter` with 6 routes and `/dashboard` default redirect |
| `frontend/src/App.css` | Emptied Vite template stylesheet (styles live in `design-system.css`) |
| `frontend/src/index.css` | Emptied Vite template stylesheet |
| `frontend/src/styles/design-system.css` | Custom CSS design system (midnight navy sidebar, off-white workspace, tabular numerals, responsive layout) |
| `frontend/src/services/api.js` | Centralized `fetch` client for all `/api/*` endpoints |
| `frontend/src/utils/regimes.js` | Regime metadata, colors (`#0d9488`, `#0891b2`, `#6366f1`, `#d97706`), variable metadata, formatters |
| `frontend/src/layouts/AppLayout.jsx` | Sidebar navigation, topbar with live API health indicator, `<Outlet />` |
| `frontend/src/components/RegimeBadge.jsx` | Consistent color-coded regime badge component |
| `frontend/src/components/LoadingState.jsx` | `LoadingState`, `ErrorState`, and `EmptyState` components |
| `frontend/src/pages/Dashboard.jsx` | Research overview: 6 stat cells, regime table, pie chart, yearly bar chart, primary model metrics, methodology |
| `frontend/src/pages/MapPage.jsx` | HTML Canvas raster rendering (125×121 ERA5 grid) for all 4 regimes, 10 variables, absolute/anomaly modes, published composite figure |
| `frontend/src/pages/Explorer.jsx` | Date picker + prev/next navigation (2021-01-01 to 2025-12-31) and all 36 experiment assignments |
| `frontend/src/pages/Analytics.jsx` | Regime population table, IMD seasonal composition chart, yearly distribution chart + table, physical interpretations |
| `frontend/src/pages/Transitions.jsx` | 4×4 transition probability matrix, raw transition counts, persistence stats, scientific findings |
| `frontend/src/pages/Performance.jsx` | Primary model metrics, Approach A & B PCA scree plots, K=3 vs K=4 rationale table, top Approach A experiments sorted by ARI |

---

## 2. Package Versions

From `frontend/package.json`:

- `react`: `^19.3.1`
- `react-dom`: `^19.3.1`
- `react-router-dom`: `^7.18.7`
- `@tanstack/react-query`: `^5.108.4`
- `recharts`: `^3.11.2`
- `lucide-react`: `^1.83.0`
- `axios`: `^1.21.1`
- `vite`: `^8.4.0`
- `@vitejs/plugin-react`: `^6.3.0`
- `oxlint`: `^1.94.0`

---

## 3. API Endpoints Connected

Verified via live HTTP requests through the Vite dev proxy (`http://localhost:5173/api` → `http://127.0.0.1:8000/api`):

| Page | Endpoint(s) | Verified Status |
|------|-------------|-----------------|
| `AppLayout` | `GET /api/health` | `200 OK` (`status: "healthy"`) |
| `Dashboard` | `GET /api/dataset`, `GET /api/regimes/distribution`, `GET /api/models/metrics` | `200 OK` (`1826` days, 5 years, `Approach_A_80pct_12_PCs_K-Means_K4`) |
| `MapPage` | `GET /api/regimes/{id}/composites?model=Approach_A_KMeans_K4`, `GET /api/figures/clustering/05_composites_Approach_A_KMeans_K4.png` | `200 OK` (`125` lats × `121` lons, 10 variables) |
| `Explorer` | `GET /api/daily/2024-06-15` | `200 OK` (`Southwest Monsoon`) |
| `Analytics` | `GET /api/regimes/distribution`, `GET /api/figures/clustering/03_population_and_yearly_robustness_2021_2025.png` | `200 OK` |
| `Transitions` | `GET /api/regimes/transitions`, `GET /api/figures/clustering/04_regime_transition_matrices_2021_2025.png` | `200 OK` (`1825` transitions) |
| `Performance` | `GET /api/models/pca`, `GET /api/models/metrics?include_all=true`, `GET /api/figures/clustering/01_clustering_metrics_comparison_2021_2025.png`, `GET /api/figures/pca/01_pca_scree_and_cumulative_variance_2021_2025.png` | `200 OK` (`75` PCs, `192` experiments) |

---

## 4. Scientific Accuracy & Fixes Applied

During verification against live `/api/models/metrics?include_all=true` responses:
- Updated `Performance.jsx` so the K=3 vs K=4 comparison table and justification text pull `silhouette_score` (`0.3485` vs `0.3310`, difference `-0.0175`) and `ari_season` (`0.5213` vs `0.5937`) dynamically from the API rather than hardcoded placeholder values.
- Corrected the metric label in `Dashboard.jsx` and `Performance.jsx` from `Min Persistence` to `Mean Persistence` to match `pm.mean_persistence` (`95.1%`).

---

## 5. Build & Runtime Verification

- **Production Build (`npm run build`)**: Exited with code `0` (`vite v8.4.0`, built in `1.29s`, generated `dist/index.html`, `dist/assets/index-fF77bRuO.css`, `dist/assets/index-BMhSSVbD.js`).
- **Dev Server & Proxy**: Vite dev server running at `http://localhost:5173/` (`200 OK`), proxying `/api/*` to FastAPI at `http://127.0.0.1:8000`.
- **Browser Visual / Console Verification**: Not completed automatically because Chrome remote debugging (`DevToolsActivePort` / port `9222`) was not active on the host machine.

---

## 6. Startup Commands

```powershell
# Terminal 1 — Backend (from project root)
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000

# Terminal 2 — Frontend (from frontend/)
npm run dev
# Open http://localhost:5173
```
