# Weather Regime Discovery — Frontend

**SIH26069 | Smart India Hackathon 2026**  
Ministry of Earth Sciences — ERA5 Weather Regime Discovery Platform

---

## Overview

React + Vite frontend for the Weather Regime Discovery research platform. Displays ERA5 reanalysis results for the Indian subcontinent (2021–2025) including interactive regime maps, daily regime explorer, analytics, and transition analysis.

**Primary scientific model:**  
Approach A · K-Means · K=4 · 12 PCA components · 80.28% explained variance · 1,826 days

---

## Prerequisites

- Node.js 18+ (developed on Node 26.13.1)
- npm 11+
- Backend running on `http://127.0.0.1:8000` (see backend README)

---

## Development

### 1. Install dependencies

```bash
cd frontend
npm install
```

### 2. Start the backend (Terminal 1)

From the project root:

```powershell
.\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

### 3. Start the frontend dev server (Terminal 2)

```bash
npm run dev
```

Open: **http://localhost:5173**

The Vite dev server proxies all `/api` requests to `http://127.0.0.1:8000`.

---

## Pages

| Route | Description |
|-------|-------------|
| `/dashboard` | Research overview: regime counts, model metrics, yearly distribution |
| `/map` | Interactive composite map — Canvas raster rendering of 125×121 ERA5 grid |
| `/explorer` | Date-by-date regime assignment for 2021-01-01 → 2025-12-31 |
| `/analytics` | Regime population, seasonal and yearly distribution |
| `/transitions` | 4×4 regime transition matrix and persistence statistics |
| `/performance` | PCA scree plots, 192-experiment clustering evaluation table |

---

## Build

```bash
npm run build
```

Output: `dist/`

---

## Tech Stack

| Library | Version | Purpose |
|---------|---------|---------|
| React | 19.x | UI framework |
| Vite | 8.x | Build tool |
| react-router-dom | 7.x | Client-side routing |
| @tanstack/react-query | 5.x | Data fetching & caching |
| recharts | 3.x | Data visualisation |
| lucide-react | 1.x | Icon system |

---

## Notes

- All scientific data is fetched from the FastAPI backend — no data is fabricated in the frontend.
- The map page uses HTML Canvas to render 125×121 ERA5 raster composites. No Leaflet/Mapbox required.
- Regime colours are consistent across all pages: Post-Monsoon (teal), SW Monsoon (cyan), Winter (indigo), Pre-Monsoon (amber).

---

*This is a research-grade platform, not an operational forecast system.*
