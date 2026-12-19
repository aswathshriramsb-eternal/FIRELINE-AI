# FIRELINE AI — ML API Integration Report (`ML_API_INTEGRATION_REPORT.md`)

## Verified Endpoints (`http://127.0.0.1:8005/`)

| Endpoint | Purpose | Verification Status |
|---|---|---|
| `GET /api/models/status` | Unified 12-model truthful status registry (technical vs scientific validation) | **PASS** (pytest + live HTTP 200) |
| `GET /api/model01/predict` & `/evaluation` | Live `.joblib` ignition risk raster, top high-risk cell drivers & CV metrics | **PASS** (`481 ms` live probe, `AI Intelligence` UI) |
| `GET /api/model02/forecast` & `/evaluation` | Multi-horizon physics+ML spread probabilities, arrival times & evaluation | **PASS** (pytest + `AI Intelligence` UI) |
| `GET /api/model03/behaviour` & `/evaluation` | Byram fireline intensity & rate of spread | **PASS** (HTTP 200 probe) |
| `GET /api/model04/impact` & `/evaluation` | Geospatial asset & settlement exposure | **PASS** (HTTP 200 probe) |
| `GET /api/model05/recommend` & `/evaluation` | MILP/Hungarian dispatch recommendations | **PASS** (HTTP 200 probe) |
| `GET /api/model06/fuel-condition` & `/evaluation` | WorldCover + VPD vegetation/fuel condition proxy | **PASS** (HTTP 200 probe) |
| `GET /api/model07/smoke` & `/evaluation` | Gaussian plume smoke advection estimate | **PASS** (HTTP 200 probe) |
| `GET/POST /api/model08/incidents`, `/ingest`, `/verify` | Hotspot verification & `[DEMO / SIMULATION]` intake | **PASS** (`Incidents` sortable UI + HTTP 200) |
| `GET /api/model09/routes` & `/evaluation` | OSM Dijkstra route exposure scoring | **PASS** (HTTP 200 probe) |
| `GET /api/model11/explain` & `/evaluation` | Local & global XAI + uncertainty decomposition | **PASS** (HTTP 200 probe) |
| `GET /api/model12/postfire` & `/evaluation` | USGS dNBR burn severity & recovery proxy | **PASS** (HTTP 200 probe) |
| `GET /api/predict`, `/api/predict/evaluate`, `/api/predict/compare` | Combined 3D/2D predictive overlays & hindcast comparison | **PASS** (HTTP 200 + `model_01/02_artifact_eval` attached) |
