# FIRELINE AI — Feature Status Matrix

| Feature | Classification | Verification Evidence |
|---|---|---|
| 64×64 Wildfire Cellular Automata (100 m, 10-min step) | **PASS** | `pytest backend/tests` (22 passed); live `+1` Step advanced `T+0h 30m` -> `T+0h 40m` |
| Nilgiris Real DEM & ESA WorldCover Integration | **PASS** | Loaded `Ooty–Coonoor, Nilgiris · 6.4×6.4 km Real DEM & ESA WorldCover` |
| 3D Nilgiris Digital Twin (`Scene3D` + `DistrictExplorer3D`) | **PASS** | Rendered WebGL canvases (`1098×619`, `1078×818`) with terrain, trees, fire, smoke, units |
| 2D Geospatial Grid & Layer Overlays | **PASS** | `ForestCanvas` & layer toggles (`forest`, `elevation`, `fuel`, `moisture`, `wind_exposure`, `ai_risk`, `spread_risk`, `vulnerability`) |
| Predictive AI Portfolio (Models 01–09, 11–12) | **PASS** | `11 / 11 Verified` in `SystemHealthView`; `AIPredictionsView` renders Ranked Vulnerable Regions & hindcast |
| Incident Management & Verification (Model 08) | **PASS** | `IncidentsView` loads, filters, submits `[DEMO / SIMULATION]` incidents, and updates verification state |
| Analytics & CSV / JSON Export | **PASS** | `AnalyticsPanel` renders Plotly charts, fleet telemetry, and `Export CSV` / `Export JSON Report` |
| Baseline vs Optimised Strategy Comparison | **PASS** | `CompareView` & `backend/tests` deterministic comparison verified |
| Responsive Desktop (`1440×900`) & Mobile (`390×844`) | **PASS** | Browser QA confirmed `horizontallyScrolled: false` on both viewports |
| FIRELINE ALERT Backend (`FastAPI` + `SQLite` + `WS`) | **PASS** | `pytest FIRELINE-ALERT/backend/tests` (2 passed) |
| FIRELINE ALERT Android APK Build & Device Notification | **BLOCKED** | Kotlin/Compose source complete; host lacks Android SDK / Gradle / `adb` |
| Live NASA FIRMS Satellite Ingestion | **PARTIAL** | Offline fallback & local CSV support implemented; live FIRMS API requires optional user `MAP_KEY` |
