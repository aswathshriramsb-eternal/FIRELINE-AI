# FIRELINE AI — Complete Product Requirements & PS Mapping (`COMPLETE_PRODUCT_REQUIREMENTS.md`)

**Problem Statement:** Ooty Hacks 2026 — Mission 01: THE FIRELINE (Autonomous Wildfire Simulation & Containment Intelligence)

| PS Requirement | FIRELINE AI Component | Required Data | Approach | Status | Validation | Website Page |
|---|---|---|---|---|---|---|
| `64×64` grid (`100 m`, `6.4×6.4 km`) | `VirtualForest`, `CoordinateSystem` | DEM, WorldCover (`EPSG:32643`) | Exact `64×64` raster alignment | **PASS** | `run_pipeline.py` (`4,096` cells, `0.0 m` CRS error) | `Simulation Twin` |
| `10-min` simulation step | `FireSimulationEngine` | Weather timeline, fuel, slope | Physics CA engine (wind, slope, fuel, moisture) | **PASS** | Gates A–F (`SIMULATION_VALIDATION_REPORT.md`) | `Simulation Twin` |
| Ignition Risk AI | `Model 01` (`RandomForest` / `HGB` / Heuristic) | Elevation, slope, veg, moisture, weather | Spatial-block `GroupKFold` CV + heuristic | **PASS (Synthetic Labels)** | `PR-AUC 0.2117` (synthetic); `Model01IgnitionService` NaN tests | `Prediction Studio` |
| Spread Forecasting AI | `Model 02` + `SpreadForecaster` | Active fire, wind, slope, fuel, horizon | Physics Monte Carlo + Hybrid `HGB` | **PASS (Wind-Shift Rollouts)** | `10–60 min` IoU/F1/Arrival MAE + Hindcast UI | `Prediction Studio` |
| Environmental Intelligence | `Model 06` + `geospatial/` | Copernicus DEM 30m, ESA WorldCover, Open-Meteo | Reprojection + VPD dryness proxy | **PASS** | Zero invalid grid cells (`nilgiris_data_quality_report.json`) | `Env. & Fuel` |
| Resource Coordination | `Model 05` + `agents.py` | Engines (`3`), Crews (`2`), Heli (`1`) | MILP risk-aware dispatch solver | **PASS** | Multi-seed paired Wilcoxon (`p < 0.001`) | `Resource Ops` |
| Strategy Evaluation & Metrics | `CompareView`, `AnalyticsPanel` | Identical initial conditions & seeds | Baseline vs Optimised (`69.8%` nominal / `76.0%` stress reduction) | **PASS** | 20-seed benchmark (`outputs/results.md`) + CSV/JSON export | `Compare`, `Analytics` |
| Offline-Capable Software | FastAPI + Vite/Three.js + SQLite | Cached `data/` & local `dist/` | `$0` open-source stack, 0 paid APIs | **PASS** | Verified in `ZERO_COST_AUDIT.md` | `System & Models`, `Docs & Guide` |

## Supporting Innovations Beyond Mandatory PS Scope
- **Nilgiris District Multi-Scale 3D Explorer (`Nilgiris Twin`)**: `85.5 × 58.0 km` District → Regional → Local LOD explorer.
- **Incident Verification (`Incidents` — Model 08)**, **Smoke (`Model 07`)**, **Evacuation Risk (`Model 09`)**, **Post-Fire `dNBR` (`Model 12`)**, and **FIRELINE ALERT (`Model 10`)** companion mobile backend + Android app.
