# FIRELINE AI — API Connectivity & Latency Report (`API_CONNECTIVITY_REPORT.md`)

**Probe Execution:** Verified live via `httpx` + `websockets` against `http://127.0.0.1:8005` and `http://127.0.0.1:8010`.

| Endpoint / Integration | Status | Observed Latency | Verified Output |
|---|---|---|---|
| `GET /` (Production SPA HTML) | `HTTP 200` | `629.6 ms` | `835 bytes`, `<div id="root">` |
| `GET /api/health` (`8005`) | `HTTP 200` | `125.0 ms` | `status='ok', active_dataset='nilgiris'` |
| `GET /health` (`8010`) | `HTTP 200` | `125.1 ms` | `status='ok', ws_clients=0, fcm=False` |
| `POST /api/step` | `HTTP 200` | `51.7 ms` | `step=1` |
| `GET /api/models/status` | `HTTP 200` | `323.1 ms` | 12/12 inference ready |
| `GET /api/model01/predict` | `HTTP 200` | `2,729.8 ms` | 64×64 risk scores + drivers |
| `GET /api/model02/forecast?horizon_min=30` | `HTTP 200` | `171.0 ms` | Spread probability & perimeter |
| `GET /api/model03/behaviour` | `HTTP 200` | `29.0 ms` | Byram intensity / ROS |
| `GET /api/model04/impact` | `HTTP 200` | `698.4 ms` | OSM exposure overlay |
| `GET /api/model05/recommend` | `HTTP 200` | `282.4 ms` | MILP dispatch assignments |
| `GET /api/model06/fuel-condition` | `HTTP 200` | `29.6 ms` | Fuel + Sentinel-2 NDVI/NDMI |
| `GET /api/model07/smoke?horizon_min=30` | `HTTP 200` | `19.9 ms` | Plume region & AQI context |
| `GET /api/model08/incidents` | `HTTP 200` | `9.6 ms` | Clustered detections |
| `GET /api/model09/routes` | `HTTP 200` | `1,314.5 ms` | OSM route risk segments |
| `GET /api/model11/explain` | `HTTP 200` | `3,341.3 ms` | Feature attribution & uncertainty |
| `GET /api/model12/postfire` | `HTTP 200` | `51.6 ms` | Recovery index baseline |
| `POST /api/model06/sync-sentinel2` (Live CDSE) | `HTTP 200` | `4,497.8 ms` | `ndvi=0.74, ndmi=0.198, token_cached=True` |
| `POST /api/model08/sync-firms` (Live NASA) | `HTTP 200` | `2,631.3 ms` | `count=0` (live Nilgiris 5d query) |
