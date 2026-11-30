# Phase 13 — Design System & Shared Component Specification (`SIH26069`)

**Methodology Credit:** Refined using the installed [`unslop`](https://heydamir.design/unslop) design methodology by Damir Sokolovsky (`@heydamir`), licensed under `CC BY 4.0`.

---

## 1. Approved Five-Line Design Direction

- **Product:** An interactive meteorological research console for exploring five-year ERA5 Indian weather regimes (`2021–2025`), spatial composites, daily classifications, temporal transitions, and clustering diagnostics.
- **Character:** Exact, observational, calm.
- **Visual World:** Meteorological observatory instruments, synoptic weather charts, and printed climatological atlases.
- **Moments:** The calibrated spatial composite raster canvas with live cursor coordinate readout on `/map`, paired with the row-normalized transition probability matrix and Recharts regime charts using tabular figures.
- **Signature:** Hairline `4px` regime-hue keybars (`.panel--keybar`, `.stat-cell--keybar`, `.callout-card`) and tabular monospace coordinate and metric readouts.

---

## 2. Design Tokens (`frontend/src/styles/design-system.css`)

| Token Category | Key Values | Purpose & Contrast Compliance |
|---|---|---|
| **Surface & Neutral Ramp** | `--surface-page: #f5f7fa`, `--surface-card: #ffffff`, `--surface-raised: #f8fafc`, `--border-hairline: rgba(15, 23, 42, 0.09)`, `--border-strong: rgba(15, 23, 42, 0.16)` | Cool slate-paper neutrals preventing glare while keeping card boundaries crisp. |
| **Navigation Marine Ink** | `--navy-900: #0d1428`, `--navy-800: #111d3a`, `--navy-700: #162248`, `--sidebar-text: #e2e8f0`, `--sidebar-muted: #94a3b8`, `--sidebar-accent: #22d3ee` | `240px` desktop sidebar (`60px` collapsed rail `≤1024px`) with `>= 5.9:1` contrast for muted sidebar metadata. |
| **Accessible Text Roles** | `--text-primary: #0f172a` (`17.4:1`), `--text-secondary: #475569` (`8.58:1`), `--text-muted: #64748b` (`4.76:1`) | Eliminated low-contrast `#94a3b8` (`2.56:1`) on white cards across all pages. |
| **Scientific Regime Palette** | `--regime-0: #0d9488`, `--regime-1: #0891b2`, `--regime-2: #6366f1`, `--regime-3: #d97706` (`-bg`: `#ccfbf1`, `#cffafe`, `#e0e7ff`, `#fef3c7`) | Exact meteorological regime hues preserved; badge/button foreground text paired with darker accessible inks (`#0f766e`, `#0e7490`, `#4338ca`, `#92400e`). |
| **Typography** | `--font-sans: 'Inter'`, `--font-mono: 'IBM Plex Mono'` (`index.html` loads `Inter 400;500;600` & `IBM Plex Mono 400;500`) | Eliminated `700` bold figures and faux bold synthesis; `.stat-value` set to `500` tabular (`1.5rem`); sentence-case labels without uppercase wide tracking. |
| **Spacing & Shell Geometry** | `4px` scale (`--space-1..12`), `--sidebar-width: 240px`, `--topbar-height: 60px`, `--content-max: 1440px` | Fits sidebar brand title cleanly on one line and leaves generous chart width. |
| **Nested Border Radii** | `--radius-lg: 12px` (panels), `--radius-md: 8px` (controls, inputs, stat cells), `--radius-sm: 6px` (tags, badges) | Consistent inner-to-outer nested radius hierarchy. |
| **Motion** | `--ease: cubic-bezier(0.22, 1, 0.36, 1)`, `--duration: 160ms` | Transitions restricted to `color`, `background-color`, `border-color`, `opacity`, and `transform`. |

---

## 3. Shared Component Standardisation

- **`AppLayout.jsx`:** Standardized `16px` Lucide icons (`strokeWidth={1.5}`), semantic `<aside>`/`<nav>` landmarks, single-line `"Weather Regime Discovery"` header inside the `240px` rail, sentence-case `"Analysis views"` section label, `<h1>` topbar title, and accessible `role="status"` API connection pill.
- **`LoadingState.jsx`:** Replaced raw Unicode `⚠` with accessible Lucide `<AlertTriangle size={20} strokeWidth={1.5} />` and `<Inbox />` icons; removed the exposed Windows `venv\Scripts\...` shell snippet from user-facing `ErrorState` text.
- **`RegimeBadge.jsx`:** Added high-contrast accessible foreground ink mapping (`BADGE_INK`) per regime paired with CSS `white-space: nowrap; flex-shrink: 0;` to stop multi-line `"Southwest Monsoon"` wrapping inside tables; removed unused `getRegimeColor` import.
- **`App.jsx`:** Implemented `React.lazy` + `<Suspense>` route-level code splitting across all six pages with `<LoadingState />` fallback, preserving every route (`/`, `/dashboard`, `/map`, `/explorer`, `/analytics`, `/transitions`, `/performance`).
- **Grid & Table Containment (`design-system.css`):** Added `min-width: 0` across `.main-content`, `.page-content`, `.panel`, `.stat-cell`, `.grid-2`, `.grid-2-weighted`, `.grid-3`, and `.table-scroll` / `.panel-body--flush` containers, resolving mobile viewport clipping.
