# Phase 13 — Functionality Verification Report (`SIH26069`)

**Verification Environment:** Live FastAPI backend (`uvicorn backend.app.main:app` on `http://127.0.0.1:8000`) + Vite server (`http://127.0.0.1:5173`), driven via headless Google Chrome DevTools Protocol (`scratch/cdp_qa.py`).

---

## 1. Route & Navigation Verification

| Route Checked | Result | API Status Indicator | Rendered Visuals & Key Content |
|---|---|---|---|
| `/` | Redirects to `/dashboard` | `API connected` | Confirmed `window.location.pathname === "/dashboard"` |
| `/dashboard` | **PASS** | `API connected` | 6 summary metrics, 4-regime table (`4` rows), `10` Recharts `.recharts-surface` nodes (Donut + Stacked Bar), 6 primary model metrics, 6 methodology steps |
| `/map` | **PASS** | `API connected` | Control panel, `<canvas>` `121×125`, calibrated colorscale legend, live coordinate hover readout, regime description, static PNG composite (`naturalWidth > 0`) |
| `/explorer` | **PASS** | `API connected` | Date input, `Apply date` / `Previous` / `Next` stepping controls, primary regime card, physical context, 36-experiment assignment table (`appA_K-Means_k4` tagged `Primary`) |
| `/analytics` | **PASS** | `API connected` | Regime population table, `10` Recharts `.recharts-surface` elements (Seasonal % Bar + Annual Stacked Bar), 2021–2025 tabular breakdown, 4 interpretation callout cards, robustness PNG |
| `/transitions` | **PASS** | `API connected` | Persistence stat cards, `4×4` color-coded probability matrix, raw transition counts table (`0` Winter↔SW Monsoon verified), 2 finding callout cards, transition matrix PNG |
| `/performance` | **PASS** | `API connected` | 6 primary metrics, Approach A & B PCA scree charts (`4` `.recharts-line-curve` paths), `K=3 vs K=4` table, `192`-experiment & PCA PNGs, top 12 Approach A experiments table |

---

## 2. Interactive & API Integration Checks

- **Interactive Map Controls (`/map`):**
  - Initial default load: `Anomaly Composite — Precipitation` (`Southwest Monsoon`).
  - Clicked `Winter` button, switched `<select id="map-variable-select">` to `temperature_mean`, clicked `Absolute`:
    - Composite title updated cleanly to **`Absolute Composite — Temperature (Mean)`**.
    - Legend updated to **`Temperature (Mean)`**.
    - Dispatched pointer `mouseMoved` over `<canvas>` center: live hover readout updated to **`21.50°N, 83.00°E → 21.98 K`**.
- **Daily Regime Explorer Controls (`/explorer`):**
  - Initial default date: **`2024-06-15`**.
  - Clicked `Next`: updated date and assignment table cleanly to **`2024-06-16`**.
  - Clicked `Previous`: returned cleanly to **`2024-06-15`**.
- **Broken Assets / Console / Network Audit:**
  - `brokenImgs`: `[]` across all 30 route × viewport checks (`0` broken static PNG figures).
  - `console_errors`: `[]` (`0` console errors).
  - `exceptions`: `[]` (`0` uncaught JS exceptions).
  - `network_errors`: `[]` (`0` failed API or asset requests).
