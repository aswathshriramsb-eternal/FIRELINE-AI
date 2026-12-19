# FIRELINE AI — Complete Website Analysis (Phase 1)

**Inspection Date:** 2026-12-19  
**Application URL:** `http://127.0.0.1:8005/`

---

## 1. Technology Stack & Entry Points

- **Frontend (`frontend/`):** React 19 (`^19.1.0`), TypeScript (`~5.8.3`), Vite (`^6.3.5`), Tailwind CSS v4 (`@tailwindcss/vite`), Three.js (`^0.187.0`) + `@react-three/fiber` + `@react-three/drei`, `plotly.js-dist-min` (`^3.0.1`), `lucide-react` (`^0.511.0`).
- **Backend (`backend/api/main.py`):** FastAPI (`2.0.0`) serving `/api/*` endpoints and static production assets (`frontend/dist/`).
- **Companion Alert Service (`FIRELINE-ALERT/`):** Standalone FastAPI + SQLite + WebSocket server (`FIRELINE-ALERT/backend/`) and Kotlin/Jetpack Compose Android client (`FIRELINE-ALERT/android-app/`).

---

## 2. Existing Pages, Components & Data Connections

| View / Tab | Primary Component | Backend APIs / Data | Purpose & Assessment |
|---|---|---|---|
| **Simulation Twin** (`grid`) | `App.tsx`, `Scene3D.tsx`, `ForestCanvas.tsx`, `CellInspector.tsx` | `/api/state`, `/api/step`, `/api/reset`, `/api/ignite`, `/api/config`, `/api/cell`, `/api/predict` | Core 64×64 (100 m, 10-min step) 3D/2D wildfire simulation; right-side panel stacks controls, inspector, and units vertically. |
| **Nilgiris Twin** (`district`) | `DistrictExplorer3D.tsx`, `GeographicControls.tsx`, `LayerControlPanel.tsx`, `DynamicLegend.tsx` | `/api/district/overview`, `/api/district/local`, `/api/district/select-area` | Multi-scale 85.5 × 58 km Nilgiris explorer with LOD, OSM overlays, and 6.4×6.4 km simulation area selector. |
| **AI Intelligence** (`predict`) | `AIPredictionsView.tsx` | `/api/predict`, `/api/predict/evaluate`, `/api/predict/compare` | Ranked vulnerable regions, spatial-block CV metrics (or transparent heuristic fallback), feature importance, hindcast overlap map. |
| **Incidents** (`incidents`) | `IncidentsView.tsx` | `/api/models/08/incidents`, `/api/models/08/ingest`, `/api/models/08/verify` | Hotspot clustering, 5-state verification workflow, `[DEMO / SIMULATION]` submission, search & status filter. |
| **Analytics** (`analytics`) | `AnalyticsPanel.tsx`, `PlotlyChart.tsx` | `simState` + `staticData` | Burned area, active burning cells, risk distribution, fleet telemetry, CSV & JSON report export. |
| **Compare** (`compare`) | `CompareView.tsx` | `/api/compare`, `/api/compare/batch`, `/api/snapshot`, `/api/snapshots` | Deterministic Baseline vs Optimised strategy comparison & saved run snapshots. |
| **System & Models** (`system`) | `SystemHealthView.tsx` | `/api/health`, `/api/models/{num}/evaluation` | Live connectivity, offline dataset status, 11-model portfolio inputs, timestamps & limitations. |
| **Data & Docs** (`docs`) | `DataSourcesView.tsx` | `staticData.geo` | Dataset provenance, licences, and 4-step hackathon workflow. |
