# FIRELINE AI — Existing Feature Inventory (Phase 1)

| Area | Implemented Components | Current Status at Inspection |
|---|---|---|
| **3D Digital Twin** | `Scene3D.tsx`, `TerrainMesh.tsx`, `ForestInstances.tsx`, `FireAndSmoke3D.tsx`, `Agents3D.tsx`, `PredictionOverlay3D.tsx`, `DistrictExplorer3D.tsx` | Working; uses `Three.js` + `R3F` with Nilgiris DEM + synthetic fallback |
| **2D Geospatial Grid** | `ForestCanvas.tsx`, 8 map layers (`forest`, `elevation`, `fuel`, `moisture`, `wind_exposure`, `ai_risk`, `spread_risk`, `vulnerability`) | Working |
| **Simulation Engine** | 64×64 grid (100 m cells, 10-min steps), `start/pause/step/reset`, click-to-ignite, weather overrides, unit tracking | Working |
| **Predictive AI (Models 01–09, 11–12)** | `AIPredictionsView.tsx`, `SystemHealthView.tsx`, `/api/predict*`, `/api/models/{num}/evaluation` | Working; `SystemHealthView` shows only binary status instead of model inputs/outputs/limitations |
| **Incident Management (Model 08)** | `IncidentsView.tsx`, `/api/models/08/incidents`, `/api/models/08/ingest`, `/api/models/08/verify` | Working with a minor `useEffect` dependency re-fetch bug on row selection |
| **Strategy Comparison** | `CompareView.tsx`, `/api/compare`, `/api/compare/batch`, snapshot saving | Working |
| **Analytics & Reporting** | `AnalyticsPanel.tsx` (Burned Area, Active Burning, Risk Distribution, Fleet Telemetry, AI Risk Transparency) | Missing downloadable CSV / JSON simulation report export |
| **Visual Design Tokens** | `frontend/src/index.css` | Uses `#0b0f12` / `#171d22` slate theme instead of the target `#101512` / `#1B2720` / `#36B879` / `#FF623E` dark forest command-centre tokens |
