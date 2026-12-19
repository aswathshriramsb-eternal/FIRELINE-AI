# FIRELINE AI — System Architecture (`SYSTEM_ARCHITECTURE.md`)

## End-to-End Pipeline Flow
```text
Environmental Data (Copernicus DEM 30 m · ESA WorldCover 10 m · OSM · Open-Meteo)
        │
        ▼
Geospatial Preprocessing (backend/geospatial/run_pipeline.py · EPSG:32643 · 64×64 @ 100 m)
        │
        ├──► Ignition Risk (Model 01) ◄── model_01_ignition.joblib + Heuristic Fallback
        ├──► Fuel & Environmental Intel (Model 06)
        ├──► Fire Simulation Engine (FireSimulationEngine · 10-min discrete steps)
        │         ├──► Spread Forecasting (Model 02 · model_02_spread.joblib + Monte Carlo)
        │         ├──► Fire Behaviour (Model 03 · Byram 1959 kW/m, ROS, flame length)
        │         ├──► Impact, Smoke & Route Planning (Models 04, 07, 09, 12)
        │         └──► Resource Optimisation (Model 05 · scipy.optimize.milp)
        │
        ▼
FastAPI Server (backend/api/main.py :8005) ──► NEXUS COMMAND React + Three.js UI (12 Workspaces)
        │
        └──► Decoupled Alert Companion (FIRELINE-ALERT :8010 FastAPI + SQLite + WS)
```

## Design & Execution Principles
- **Strict Separation:** AI forecasts and risk scores never overwrite active simulation burn states.
- **Offline First:** All spatial grids, ML `.joblib` artefacts, evaluation JSONs, and Vite/Plotly/Three.js bundles execute 100% locally.
- **Zero Paid Services:** Verified in `ZERO_COST_AUDIT.md` (`$0.00` runtime cost).
