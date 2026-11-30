# Phase 13 — Pre-Refinement UI & Architecture Audit (`SIH26069`)

**Project:** Weather Regime Discovery in a National Big Data Archive (`SIH26069`)  
**Audit Date:** 2026-11-30  
**Scope:** Read-only pre-refinement baseline audit of the React + Vite frontend (`frontend/`), verification of the installed `unslop` skill, baseline build/lint/test execution, and baseline browser screenshot capture across all six application routes.  
**Modification Status:** Zero application, backend, test, config, model, or data files were modified.

---

## 1. Verified `unslop` Skill Installation & Workflow Instructions

- **Skill Status:** **Installed and accessible** at `<USER_HOME>/.gemini/config/skills/unslop/SKILL.md` (`236` lines; companion references in `references/signs.md`, `references/tokens.md`, `references/visuals.md`, `references/refs.md`, `references/effects.md`, `references/rtl.md`). An untracked upstream repository mirror also exists inside `<PROJECT_ROOT>/unslop/`.
- **Attribution Requirement:** `unslop` by Damir Sokolovsky (`@heydamir`, `https://heydamir.design/unslop`), licensed under `CC BY 4.0` (attribution must be preserved in copies/adaptations).
- **Mandatory `unslop` Execution Protocol:**
  1. **Look at the screen:** Render the live UI and inspect screenshots across routes rather than auditing code alone.
  2. **Audit against `references/signs.md`:** Catalog every visual, typographic, spacing, color, icon, copy, component, and motion issue with exact file locations.
  3. **Assess slop intensity (`Heavy`, `Light`, or `No slop`):** Here, the application exhibits **Light-to-Moderate slop** — the existing dark-navy/slate-light palette already avoids heavy AI clichés (no purple-violet gradients, neon glows, blurred blobs, or emoji navigation icons), so structural craft polish should preserve the existing scientific domain palette while fixing typography, contrast, badge wrapping, spacing rhythm, chart hierarchy, mobile containment, and dead code.
  4. **Define 5-line Direction & wait for approval before editing:** (`Product`, `Character`, `World`, `Moments`, `Signature`) — proposed in Section 9 below for user review.
  5. **Execute 9 passes in strict order:** `1. Spacing` (4px grid) → `2. Color` (neutral ramp + contrast ≥ 4.5:1 + single accent restraint) → `3. Icons` (uniform Lucide size/stroke, zero Unicode symbol fallbacks) → `4. Copy` (sentence case, consistent number precision, UK/US spelling consistency, remove dev commands from UI errors) → `5. Type` (weights 400–600, remove uppercase tracked labels, tabular numerals) → `6. Layout` (sidebar proportions, mobile containment, asymmetric hierarchy) → `7. Details` (nested radii `12–16px` cards / `8–10px` controls, unified stat rows) → `8. Visuals` (clean spatial map framing without dark bezel) → `9. Motion` (unified `cubic-bezier(0.22, 1, 0.36, 1)` curve, controlled/non-stalling chart transitions).
  6. **Final Checklist & Visual Verification:** Re-lint, rebuild, re-run tests, and re-capture screenshots to confirm zero remaining `signs.md` issues.

---

## 2. Frontend Framework & Architecture

- **Framework & Build Tooling (`frontend/package.json`):**
  - React `^19.3.1` + `react-dom` `^19.3.1`
  - Vite `^8.4.0` with `@vitejs/plugin-react` `^6.3.0`
  - Routing: `react-router-dom` `^7.18.7` (`BrowserRouter` in `frontend/src/App.jsx`)
  - Server State / Caching: `@tanstack/react-query` `^5.108.4` (`QueryClient` in `frontend/src/main.jsx` with `staleTime: 5 min`, `retry: 2`, `refetchOnWindowFocus: false`)
  - Charts: `recharts` `^3.11.2`
  - Icons: `lucide-react` `^1.83.0`
  - Linter: `oxlint` `^1.94.0` (configured via `frontend/.oxlintrc.json`)
  - Declared but **unused**: `axios` `^1.21.1` (actual requests in `frontend/src/services/api.js` use native `fetch`).
  - **No Tailwind CSS:** Styling is pure custom CSS in `frontend/src/styles/design-system.css` (`523` lines) plus extensive inline `style={{ ... }}` objects inside JSX pages.
- **Fonts (`frontend/index.html`):** Loads Google Fonts `Inter` (`300;400;500;600;700`) and `IBM Plex Mono` (`400;500`).
- **API Proxy (`frontend/vite.config.js`):** Dev server on port `5173` proxies `/api/*` → `http://127.0.0.1:8000`. Production builds optionally read `VITE_API_BASE_URL` (documented in `frontend/.env.example`).

---

## 3. Exact Six Pages & Routes (`frontend/src/App.jsx` & `AppLayout.jsx`)

| Route | Sidebar Label | Topbar Title | Topbar Subtitle | Source Component |
|---|---|---|---|---|
| `/` | *(Redirect)* | — | Redirects `<Navigate to="/dashboard" replace />` | `frontend/src/App.jsx` |
| `/dashboard` | `Research Dashboard` | `Research Dashboard` | `ERA5 five-year analysis overview — 2021–2025` | `frontend/src/pages/Dashboard.jsx` (`252` lines) |
| `/map` | `Interactive Map` | `Interactive Weather Map` | `Physical regime composites — Approach A, K-Means K=4` | `frontend/src/pages/MapPage.jsx` (`354` lines) |
| `/explorer` | `Daily Explorer` | `Daily Regime Explorer` | `Date-by-date regime assignment, 2021-01-01 to 2025-12-31` | `frontend/src/pages/Explorer.jsx` (`202` lines) |
| `/analytics` | `Regime Analytics` | `Regime Analytics` | `Population, seasonal distribution, and regime characteristics` | `frontend/src/pages/Analytics.jsx` (`230` lines) |
| `/transitions` | `Transition Analysis` | `Transition Analysis` | `Regime persistence and daily transition probabilities` | `frontend/src/pages/Transitions.jsx` (`216` lines) |
| `/performance` | `Model Performance` | `Model Performance` | `PCA decomposition and clustering evaluation metrics` | `frontend/src/pages/Performance.jsx` (`276` lines) |

---

## 4. Existing Shared Components, Utilities & Styling Structure

- **Shell Layout (`frontend/src/layouts/AppLayout.jsx`, `85` lines):**
  - Fixed left sidebar (`220px` desktop, `56px` collapsed at `≤1024px`) with `#0d1428` (`--navy-900`) background, `Wind` icon + 2-line `"Weather Regime Discovery"` title, `"SIH26069 · MoES"` monospace tag, `6` `NavLink` items, and ERA5 domain metadata footer.
  - Sticky `56px` white topbar with active route title/subtitle and live `/api/health` connection dot (`API connected` / `API unavailable`).
  - Main fluid container constrained to `max-width: 1280px` with `32px` (`--space-8`) padding (`16px` at `≤768px`).
- **Shared Components (`frontend/src/components/`):**
  - `LoadingState.jsx` (`28` lines): Exports `LoadingState`, `ErrorState`, and `EmptyState`.
  - `RegimeBadge.jsx` (`20` lines): Colored dot + regime pill (`size='sm'|'md'`) backed by `REGIME_META`.
- **Services & Domain Metadata:**
  - `frontend/src/services/api.js` (`61` lines): Centralized `fetch` client (`getHealth`, `getDataset`, `getRegimes`, `getDistribution`, `getTransitions`, `getCompositeList`, `getComposite`, `getDaily`, `getPCA`, `getMetrics`, `figureUrl`) and static figure filename arrays.
  - `frontend/src/utils/regimes.js` (`97` lines): Single source of truth for `REGIME_META` (`0: Post-Monsoon` `#0d9488`, `1: Southwest Monsoon` `#0891b2`, `2: Winter` `#6366f1`, `3: Pre-Monsoon` `#d97706`), `VARIABLE_META`, `IMD_SEASONS`, and `fmtMetric` / `fmtPct` helpers.
- **Stylesheets:**
  - `frontend/src/styles/design-system.css` (`523` lines): Defines color/typography/spacing/radius/shadow/motion CSS custom properties, reset, shell, `.panel`, `.stat-row` / `.stat-cell`, `.regime-badge`, `.btn`, `.field-select`, `.data-table`, `.grid-2` / `.grid-3` / `.stack`, `.tag`, and `@media (max-width: 1024px | 768px | 480px)` rules.
  - `frontend/src/App.css` & `frontend/src/index.css` (`1` line each): Intentionally empty placeholders.

---

## 5. Page-by-Page Visual Observations (From Captured Baseline Screenshots)

All six routes loaded cleanly with `API connected` (green status dot) against the live local backend (`127.0.0.1:8000`) and Vite server (`127.0.0.1:5173`):

1. **`/dashboard` (`01_dashboard.png`, `07_dashboard_mobile_390.png`):**
   - Renders 6 equal-width KPI cards (`Study Period`, `Daily Obs.`, `Grid Resolution`, `Spatial Domain`, `PCA Variance`, `Silhouette`), followed by a 2-column row (`Four Identified Weather Regimes` table + `Regime Frequency Distribution` donut card), `Year-by-Year Regime Composition` bar chart, `Primary Model Evaluation Metrics` card, and `Scientific Methodology` 6-step grid.
   - **Visual Issues:**
     - `Southwest Monsoon` badge in the table wraps onto two tall lines while sibling badges (`Post-Monsoon`, `Winter`, `Pre-Monsoon`) sit on one line, giving uneven row heights (`01_dashboard.png`).
     - Numeric precision is inconsistent on the same screen: `0.331` in the top Silhouette card vs `0.3310` in the bottom metrics panel; `80.3%` in the top card vs `80.28%` in the table subtitle.
     - Recharts animations (`isAnimationActive` default `true`) left the donut arcs and annual stacked bars blank/unpainted when captured during initial mount under headless `--virtual-time-budget=5000`.
     - **Responsive mobile bug (`07_dashboard_mobile_390.png`):** Narrow viewport overflows horizontally — the right column of `.stat-row` and the right half of the `Four Identified Weather Regimes` table clip off the right edge because `.panel` / `.grid-2` lack `min-width: 0` containment around `.panel-body--flush` tables.

2. **`/map` (`02_map.png`):**
   - Renders top control bar (`WEATHER REGIME` buttons, `VARIABLE` `<select>`, `DISPLAY` toggle, selected regime badge), a full-width dark-framed canvas map rendering `Anomaly Composite — Precipitation`, continuous colorscale bar (`-3.6` to `19.0` `Precipitation · mm/day`), physical description card, and static `05_composites_Approach_A_KMeans_K4.png` figure below.
   - **Visual Issues:**
     - Harsh dark `#0a0f1e` (`--navy-950`) theater box around a bright white-and-coral `600×460` gridded square creates a stark contrast mismatch inside a light theme, with tiny `10px` `rgba(255,255,255,0.4)` lat/lon corner markers stranded far from the raster plot edges.
     - Selecting `Temperature (Mean/Min/Max)` displays `"K"` in `ColorLegend` alongside Celsius numbers (`°C` vs `"K"` bug in `regimes.js` & backend `config.py`).
     - Code contains unused hover state (`hoveredCell`), unused `labels` array, and unused `Info` / `ZoomIn` icon imports, indicating an incomplete hover tooltip feature.

3. **`/explorer` (`03_explorer.png`):**
   - Clean date picker bar (`2024-06-15`, `Go`, `Previous`/`Next` buttons), 2-column `Primary Regime Assignment` + `Regime Physical Context` cards, and `All 36 Experiment Assignments` table below.
   - **Visual Issues:** Minimal — minor inconsistency between native browser `dd-mm-yyyy` input formatting (`15-06-2024`) and ISO monospace readout (`2024-06-15`), plus raw column IDs (`appA_K-Means_k3`) and left accent border radius clipping (`borderLeft: 4px solid ...` on a rounded `.panel`).

4. **`/analytics` (`04_analytics.png`):**
   - Shows `Regime Population Summary` table + `Seasonal Regime Composition` stacked bar chart, `Annual Regime Distribution` bar chart + tabular year matrix (`2021–2025`), 4-card `Regime Physical Interpretations` grid, and static `03_population_and_yearly_robustness_2021_2025.png`.
   - **Visual Issues:** Same `Southwest Monsoon` badge multi-line wrapping in the table; Recharts bars unpainted at initial `--virtual-time-budget=5000` snapshot frame; duplicates data already presented on `/dashboard`; right-aligned panel subtitles use `--slate-400` (`#94a3b8` on `#ffffff` = `2.56:1` contrast).

5. **`/transitions` (`05_transitions.png`):**
   - Renders 5-card persistence summary strip (`1,825`, `91.8%`, `98.2%`, `95.9%`, `94.4%`), color-coded `4×4` `Daily Transition Probability Matrix`, raw `Transition Counts` table with green `✓` on `0` Winter↔SW Monsoon, 2-column `Scientific Findings` callout cards, and static transition matrix figure.
   - **Visual Issues:**
     - White `#ffffff` diagonal percentages (`91.8%`, `98.2%`, `95.9%`, `94.4%`) over translucent teal (`--regime-0` `#0d9488`) fall below WCAG AA `4.5:1` contrast (`~3.7:1`), reducing readability.
     - Mixed formatting (`1,825` vs `1826 days − 1`; `12.2 d avg` vs `55.1 days`; `91.8%` vs `91.81%`).
     - In `Scientific Findings`, `cyan-600` (`#0891b2`) text on `cyan-100` (`#cffafe`) has borderline contrast (`~3.3:1`), and right-aligned card labels use `#94a3b8` (`2.56:1`).

6. **`/performance` (`06_performance.png`):**
   - Shows 6-KPI `Primary Model` strip (`0.3310`, `1.2488`, `1389.1`, `0.5937`, `95.1%`, `24.7 d`), side-by-side Approach A & Approach B Recharts PCA scree plots, `K=3 vs K=4 Comparison` table + rationale, two large static PNG panels (`192-Experiment Overview` and `PCA Scree/EOF`), and `Top Approach A Experiments by ARI` table.
   - **Visual Issues:**
     - Equal-width 6-card KPI row, crowded Approach B x-axis ticks (`1 3 5 7 ... 75`), Recharts curves unpainted during initial virtual-time animation capture (`06_performance.png`), and redundant presentation of both interactive scree charts AND a static scree PNG below (`7` vertical panels total, 7 unused Recharts imports/`kmAdata`).

---

## 6. Functional Dependencies Map

| Page / Module | Backend Endpoints / Assets Consumed | Key Query Keys / Libraries |
|---|---|---|
| `AppLayout.jsx` | `GET /api/health` | `['health']`, `lucide-react` |
| `Dashboard.jsx` | `GET /api/dataset`, `GET /api/regimes/distribution`, `GET /api/models/metrics` | `['dataset']`, `['distribution']`, `['metrics']`, `recharts` (`PieChart`, `BarChart`) |
| `MapPage.jsx` | `GET /api/regimes/{id}/composites?model=Approach_A_KMeans_K4`, `/api/figures/clustering/05_composites_Approach_A_KMeans_K4.png` | `['composite', selectedRegime]`, HTML5 `<canvas>` (`125×121`) |
| `Explorer.jsx` | `GET /api/daily/{date}` | `['daily', selectedDate]` |
| `Analytics.jsx` | `GET /api/regimes/distribution`, `/api/figures/clustering/03_population_and_yearly_robustness_2021_2025.png` | `['distribution']`, `recharts` (`BarChart`) |
| `Transitions.jsx` | `GET /api/regimes/transitions`, `/api/figures/clustering/04_regime_transition_matrices_2021_2025.png` | `['transitions']` |
| `Performance.jsx` | `GET /api/models/pca`, `GET /api/models/metrics?include_all=true`, `/api/figures/clustering/01_clustering_metrics_comparison_2021_2025.png`, `/api/figures/pca/01_pca_scree_and_cumulative_variance_2021_2025.png` | `['pca']`, `['metrics-all']`, `recharts` (`LineChart`) |

---

## 7. Baseline Git, Build, Lint & Test Results

- **Git Working Tree (`git status --short`):** Existing untracked project directories preserved untouched (`.gitignore`, `README.md`, `backend/`, `configs/`, `data/`, `docs/`, `frontend/`, `models/`, `outputs/`, `reports/`, `requirements.txt`, `scratch/`, `src/`, `tests/`, `unslop/`, `weather_regimes/`).
- **Frontend Lint (`npm run lint` in `frontend/`):**
  - Result: **`0` errors, `25` warnings** (`oxlint`, `95ms`, `14` files).
  - All `25` warnings are `eslint(no-unused-vars)` across `RegimeBadge.jsx` (`1`), `Analytics.jsx` (`1`), `Performance.jsx` (`7`), `Dashboard.jsx` (`5`), `Transitions.jsx` (`2`), `MapPage.jsx` (`9`).
- **Frontend Production Build (`npm run build` in `frontend/`):**
  - Result: **PASSED in `1.69s`** (`vite v8.4.0`, `2,833` modules transformed).
  - Output: `dist/index.html` (`0.97 kB`), `dist/assets/index-DsXmcGCh.css` (`10.16 kB`), `dist/assets/index-WWrv119M.js` (`829.33 kB`, triggers chunk-size advisory `> 500 kB`).
- **Python Test Suites (`.\venv\Scripts\python.exe -m pytest backend/tests tests -q`):**
  - Result: **`113 passed, 1 warning, 26 subtests passed in 10.73s`** (`backend/tests` = `65` tests, `tests/` = `48` tests + `26` subtests).

---

## 8. Baseline Screenshot Capture Locations

- **Browser MCP Status:** `chrome_devtools` MCP (`browser` subagent) failed with `Could not find DevToolsActivePort for chrome at ...\User Data\DevToolsActivePort (ENOENT)`.
- **Fallback Capture Method:** Google Chrome headless CLI (`--headless=new --window-size=1440,900` and `390,844` with `--virtual-time-budget=5000`) against live local Vite (`127.0.0.1:5173`) and FastAPI (`127.0.0.1:8000`) servers (servers stopped cleanly afterward).
- **Saved PNG Artifacts (`reports/phase13/screenshots/`):**
  - `reports/phase13/screenshots/01_dashboard.png` (`110,541` bytes, `1440×900`)
  - `reports/phase13/screenshots/02_map.png` (`95,345` bytes, `1440×900`)
  - `reports/phase13/screenshots/03_explorer.png` (`107,200` bytes, `1440×900`)
  - `reports/phase13/screenshots/04_analytics.png` (`94,530` bytes, `1440×900`)
  - `reports/phase13/screenshots/05_transitions.png` (`121,363` bytes, `1440×900`)
  - `reports/phase13/screenshots/06_performance.png` (`125,606` bytes, `1440×900`)
  - `reports/phase13/screenshots/07_dashboard_mobile_390.png` (`50,880` bytes, `390×844`)

---

## 9. Consolidated Issues (`signs.md` Mapping) & Proposed Phase 13 Direction

### Prioritized Problems & Limitations Found

1. **Contrast & Color Accessibility Failures:**
   - `--slate-400` (`#94a3b8`) used on white panels across subtitles/captions (`~2.56:1` contrast, fails WCAG AA `4.5:1`).
   - White text on teal `--regime-0` (`#0d9488`, `~3.74:1`) in `Transitions.jsx` matrix diagonal cells, and `cyan-600` on `cyan-100` (`~3.3:1`) in `Transitions.jsx:186-195`.
   - Font-weight `700` headings/values (`design-system.css:334`, `Dashboard.jsx:235`, `Transitions.jsx:59`).
2. **Typography & `unslop` Copy Signs:**
   - Uppercase tracked labels (`signs.md` Type): `.sidebar-section-label`, `.stat-label`, `.data-table th`, and literal uppercase strings in `MapPage.jsx:164,188,203,322` (`WEATHER REGIME`, `VARIABLE`, `DISPLAY`, `DATA SOURCE`).
   - Mixed numeric precision (`0.331` vs `0.3310`, `80.3%` vs `80.28%`, `1,825` vs `1826 days − 1`, `91.8%` vs `91.81%`).
   - Mixed UK/US spelling (`standardisation`, `Randomised`, `Characterised`, `Row-normalised`).
   - `LoadingState.jsx`: Unicode `⚠` instead of Lucide `AlertTriangle`, and exposes internal dev command `venv\Scripts\...` in error card.
3. **Layout, Spacing & Responsive Containment:**
   - Mobile horizontal overflow (`07_dashboard_mobile_390.png`): `.panel`, `.grid-2`, `.grid-3` lack `min-width: 0` grid containment and responsive table overflow wrapping; `.sidebar` is `220px` (causes 2-line brand wrap) vs `240–260px`.
   - `Southwest Monsoon` `.regime-badge` wraps onto 2 lines inside narrow table cells (`Dashboard.jsx`, `Analytics.jsx`).
   - `MapPage.jsx`: Jarring dark `--navy-950` bezel (`minHeight: 480`) isolates a light canvas raster plot and leaves tiny `10px` corner coordinates far from the data area; `hoveredCell` tooltip is unfinished.
   - Radius rhythm sits tight (`4px/6px/8px` instead of `6px` tags, `8–10px` controls, `12px` panels).
4. **Performance, Chart Rendering & Code Hygiene:**
   - Recharts default long enter animations cause incomplete/blank bars/pies under automated headless capture; disabling/shortening animations makes charts immediately readable.
   - `25` unused variable/import warnings (`npm run lint`) and unused `axios` dependency in `package.json`.
   - `829.33 kB` single JS bundle (no `React.lazy` route splitting).
5. **Known Pre-Existing Scientific / Backend Defect (Outside Pure UI Pass Unless Authorized):**
   - `temperature_mean`, `temperature_min`, and `temperature_max` display `"K"` (`frontend/src/utils/regimes.js:60-62` + `backend/app/core/config.py:105-109` + `backend/tests/test_endpoints.py:270`) even though stored composite arrays are in **`°C`**. Note: UI refinement should not silently desynchronize frontend labels from backend API payloads/tests without coordinating both layers cleanly.

### Proposed 5-Line `unslop` Direction (Awaiting Approval Before Editing)

- **Product:** An interactive meteorological research console for exploring five-year ERA5 Indian weather regimes (`2021–2025`), spatial composites, daily classifications, and clustering diagnostics for climate scientists and SIH evaluators.
- **Character:** Exact, observational, calm.
- **World:** Meteorological observatory instruments, synoptic weather charts, and printed climatological atlases (cool slate-paper neutrals, deep marine ink sidebar, restrained cyan/teal synoptic accent).
- **Moments:** The spatial composite raster canvas with calibrated meteorological colorscale on `/map`, and the row-normalized regime transition probability matrix + Recharts regime distributions with crisp tabular figures.
- **Signature:** Hairline `4px` regime-hue keybars and tabular monospace coordinate/metric readouts across tables and panels, pairing `Inter` (`400–600`) with `IBM Plex Mono` (`400–500`).
