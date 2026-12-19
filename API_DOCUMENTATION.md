# FIRELINE AI — API Documentation (`API_DOCUMENTATION.md`)

**Base URL:** `http://127.0.0.1:8005` (Digital Twin + Simulation + Models `01–09`, `11–12`)

## Core Simulation & Geospatial Endpoints
- `GET /api/health` — Backend readiness, grid size, timestep, active dataset (`nilgiris` or `synthetic`).
- `GET /api/state?include_static=true` — Full `64×64` simulation state, fleet telemetry, history, and static environmental rasters.
- `POST /api/step` — Advance engine `{ "steps": 1..24 }` (`10 min` per step).
- `POST /api/reset` — Reset engine with `{ seed, scenario_id, strategy, mode, ignitions, overrides, auto_ignite }`.
- `POST /api/ignite` — Trigger fire at `{ "y": 0..63, "x": 0..63 }`.
- `POST /api/config` — Update strategy, mode, or live weather overrides.
- `GET /api/cell?y=&x=` — Detailed cell telemetry & WGS84 coordinates.
- `POST /api/compare` & `POST /api/compare/batch` — Paired strategy evaluation under identical seeds.
- `GET /api/district/overview`, `GET /api/district/local`, `POST /api/district/select-area` — Multi-scale Nilgiris explorer & `6.4×6.4 km` extraction.

## Predictive & Intelligence Model Endpoints
- `GET /api/models/status` — Truthful 12-model status registry separating technical inference readiness from real-world validation.
- `GET /api/model01/predict` & `/api/model01/evaluation` — Model 01 `.joblib` ignition risk raster, top factors, CV benchmarks.
- `GET /api/model02/forecast` & `/api/model02/evaluation` — Model 02 hybrid spread probability, perimeter, and arrival time.
- `GET /api/model03/behaviour` & `/api/model03/evaluation` — Byram fireline intensity (`kW/m`), ROS, and flame length.
- `GET /api/model04/impact`, `/api/model05/recommend`, `/api/model06/fuel-condition`, `/api/model07/smoke`, `/api/model08/incidents`, `/api/model09/routes`, `/api/model11/explain`, `/api/model12/postfire`.

## Standalone Alert Backend (`http://127.0.0.1:8010`)
- `GET /health`, `POST /api/alerts`, `GET /api/alerts`, `POST /api/alerts/{id}/acknowledge`, `POST /api/demo/trigger-alert`, `WS /ws/alerts`.
