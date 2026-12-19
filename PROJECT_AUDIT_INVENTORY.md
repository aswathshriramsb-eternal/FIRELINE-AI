# FIRELINE AI — Project Audit Inventory (Phase 1 Discovery)

**Audit Date:** 2026-12-19  
**Workspace:** `d:\OneDrive\Documents\fireline` (plus standalone `FIRELINE-ALERT/`)

---

## 1. Technology Stack & Entry Points
- **Frontend:** React 19, TypeScript ~5.8.3, Vite 6.3.5, Tailwind CSS 4.1.7, Three.js 0.187.0, `@react-three/fiber` 9.8.2, `@react-three/drei` 10.7.9, `plotly.js-dist-min` 3.0.1, `lucide-react` 0.511.0 (`frontend/src/App.tsx`, bundled to `frontend/dist/`).
- **Backend:** FastAPI, Uvicorn, Pydantic, NumPy, SciPy, Pandas, Scikit-learn 1.10.0, Joblib, Rasterio, PyProj, Shapely, Pillow (`backend/api/main.py` served on `127.0.0.1:8005`).
- **Standalone Alert System:** `FIRELINE-ALERT/backend` (FastAPI + SQLite + WebSocket) and `FIRELINE-ALERT/android-app` (Kotlin, Jetpack Compose, Material 3, Room, OkHttp, Retrofit, osmdroid).

## 2. Frontend Tabs & Views (`frontend/src/App.tsx`)
- `grid`: **Simulation Twin** (`Scene3D`, `ForestCanvas` 2D fallback, `CellInspector`, simulation controls, weather overrides, layer toggles).
- `district`: **Nilgiris Explorer** (`DistrictExplorer3D`, `GeographicControls`, `LayerControlPanel`, `DynamicLegend`, `Select Simulation Area`).
- `predict`: **AI Predictions** (`AIPredictionsView` — ignition risk, spread forecast, vulnerable assets, hindcast evaluation).
- `analytics`: **Analytics** (`AnalyticsPanel` — Plotly charts & metrics).
- `compare`: **Compare** (`CompareView` — paired Baseline vs. Optimised strategy evaluation).
- `docs`: **Data Sources / Docs** (`DataSourcesView`).

## 3. Backend Modules & AI Portfolio
- **Core Simulation (`backend/core/`):** `config.py`, `forest.py`, `environment.py`, `fire_engine.py`, `agents.py`, `compare.py`, `risk_model.py`, `session.py`, `intelligence.py`.
- **Geospatial Pipeline (`backend/geospatial/`):** `data_loader.py`, `district_loader.py`, `area_extractor.py`, `coordinate_transform.py`, `raster_processor.py`, `terrain_processor.py`, `vegetation_processor.py`, `grid_mapper.py`, `validation.py`, `run_pipeline.py`.
- **AI Models (`backend/predictive/`):**
  - Model 01: `model_01_ignition.py` (`ignition_model.py`)
  - Model 02: `model_02_spread.py` (`spread_forecaster.py`)
  - Model 03: `model_03_behaviour.py`
  - Model 04: `model_04_impact.py` (`vulnerability.py`)
  - Model 05: `model_05_optimisation.py`
  - Model 06: `model_06_vegetation.py`
  - Model 07: `model_07_smoke.py`
  - Model 08: `model_08_detection.py`
  - Model 09: `model_09_evacuation.py`
  - Model 10: `FIRELINE-ALERT/`
  - Model 11: `model_11_xai.py`
  - Model 12: `model_12_recovery.py`

## 4. Integration Risks Identified in Discovery
1. **Frontend-to-New-Model-Endpoints Wiring:** Models 01–12 new REST endpoints (`/api/model01/*`–`/api/model12/*`, `/api/intelligence/*`) are tested via FastAPI `TestClient`, while the existing React UI primarily consumes `/api/state`, `/api/step`, `/api/predict`, `/api/compare`, and `/api/district/*`.
2. **Permissive Local CORS:** `allow_origins=["*"]` in `backend/api/main.py` and `FIRELINE-ALERT/backend/app/main.py` (acceptable for local LAN demo, must be restricted in production).
3. **Host Android SDK Absence:** `FIRELINE-ALERT/android-app/` cannot be compiled to `.apk` or run on an emulator on this workstation.
