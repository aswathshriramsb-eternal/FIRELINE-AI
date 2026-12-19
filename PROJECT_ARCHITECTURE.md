# FIRELINE AI — Project Architecture

**Platform:** FIRELINE AI — Nilgiris Forest Digital Twin (`64 × 64` grid, `100 m` resolution, `10-minute` timestep)

---

## 1. High-Level Architecture

```text
+-----------------------------------------------------------------------+
| Frontend (React 19 + TypeScript + Three.js / R3F + Drei + Plotly)     |
| - 3D Terrain & District Explorer (TerrainMesh, DistrictExplorer3D)    |
| - Simulation & Layers (FireAndSmoke3D, ForestInstances, Agents3D)     |
| - Predictive Overlays (PredictionOverlay3D, AIPredictionsView)        |
| - Analytics & Comparison (AnalyticsPanel, CompareView, DataSources)   |
+-----------------------------------+-----------------------------------+
                                    | REST JSON (127.0.0.1:8005)
+-----------------------------------v-----------------------------------+
| Backend API (FastAPI — backend/api/main.py)                           |
| - SimulationSession (backend/core/session.py)                         |
| - PredictiveService (backend/predictive/service.py)                   |
| - District & Local Area Endpoints (/api/district/*)                   |
| - Advanced Intelligence & Alert Forwarding (/api/intelligence/*)      |
+--------+--------------------------+---------------------------+-------+
         |                          |                           |
+--------v--------+      +----------v----------+     +----------v----------+
| Core Simulation |      | Geospatial Pipeline |     | Predictive AI       |
| - fire_engine   |      | - data_loader       |     | - ignition_model    |
| - forest        |      | - district_loader   |     | - spread_forecaster |
| - environment   |      | - area_extractor    |     | - vulnerability     |
| - agents        |      | - coordinate_xform  |     +---------------------+
| - compare       |      | - raster_processor  |
| - intelligence  |      | - validation        |
+-----------------+      +---------------------+
         |
         v (Optional decoupled HTTP POST)
+-----------------------------------------------+
| FIRELINE ALERT (Standalone Android + Backend) |
| - FIRELINE-ALERT/backend (FastAPI + SQLite)   |
| - FIRELINE-ALERT/android-app (Compose + Room) |
+-----------------------------------------------+
```

## 2. Offline Data Storage (`data/`)

- `data/processed/nilgiris/` — `grid.npz`, `weather.npz`, `risk_maps.npz`, `nilgiris_meta.json` (Ooty–Coonoor `6.4 km × 6.4 km` study domain).
- `data/processed/nilgiris_district/` — `district_overview.json` + `local_cache/` (Copernicus DEM GLO-30, ESA WorldCover 2021, OSM roads/water/places/accommodations).
- `data/clean/` — Cleaned baseline dataset bundle.
- `data/scenarios/ooty_coonoor_demo.json` — Reproducible demonstration scenario.
