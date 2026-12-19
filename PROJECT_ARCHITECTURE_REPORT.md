# FIRELINE AI — Project Architecture Report (Phase 1)

**Inspection Date:** 2026-12-19  
**Repository:** `d:\OneDrive\Documents\fireline`

---

## 1. High-Level Architecture

1. **Backend (`backend/`)**:
   - **Framework:** FastAPI (`backend/api/main.py`, `version="2.0.0"`) serving REST endpoints (`/api/*`) and static production build (`frontend/dist/`).
   - **Core Simulation (`backend/core/`)**: `VirtualForest` (`forest.py`), `EnvironmentTimeline` (`environment.py`), `FireEngine` (`fire_engine.py`), `TwinSession` (`session.py`), firefighting `agents.py`, `compare.py`, `risk_model.py`, `intelligence.py`.
   - **Geospatial Pipeline (`backend/geospatial/`)**: `data_loader.py`, `district_loader.py`, `area_extractor.py`, `grid_mapper.py`, `terrain_processor.py`, `vegetation_processor.py`, `raster_processor.py`, `coordinate_transform.py`, `validation.py`.
   - **Predictive AI (`backend/predictive/`)**: `service.py` + `ignition_model.py`, `spread_forecaster.py`, `vulnerability.py`, plus `model_01_ignition.py` through `model_12_recovery.py` (excluding Model 10 which lives in `FIRELINE-ALERT/`).
2. **Frontend (`frontend/`)**:
   - **Framework:** React 19 + TypeScript + Vite (`6.3.5`) + Tailwind CSS v4 (`@tailwindcss/vite`).
   - **3D Digital Twin:** `three` (`^0.187.0`) + `@react-three/fiber` (`^9.8.2`) + `@react-three/drei` (`^10.7.9`) in `frontend/src/components/twin3d/`.
   - **Analytics & Charts:** `plotly.js-dist-min` (`^3.0.1`) bundled locally in `PlotlyChart.tsx`.
3. **Companion Early Warning System (`FIRELINE-ALERT/`)**:
   - Standalone FastAPI + SQLite + WebSocket backend (`FIRELINE-ALERT/backend/`) and Kotlin/Jetpack Compose Android app (`FIRELINE-ALERT/android-app/`).

---

## 2. Baseline Verification at Inspection Start

- **Backend Automated Tests (`python -m pytest backend/tests -q`):** `22 passed, 1 warning in 11.62s`.
- **Frontend Build (`npm run build`):** `tsc -b && vite build` exited `0` (`built in 20.39s`).
- **Live Server:** `uvicorn backend.api.main:app --host 127.0.0.1 --port 8005` active.
