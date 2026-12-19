# FIRELINE AI — Feature Implementation Matrix (`FEATURE_IMPLEMENTATION_MATRIX.md`)

| Capability | Backend Module | API Endpoint | Frontend Component | Status |
|---|---|---|---|---|
| 64×64 CA Fire Engine | `backend/core/fire_engine.py` | `/api/step`, `/api/reset`, `/api/ignite` | `App.tsx`, `Scene3D.tsx`, `ForestCanvas.tsx` | **PASS** |
| Nilgiris Multi-Scale Twin | `backend/geospatial/district_loader.py` | `/api/district/overview`, `/local`, `/select-area` | `DistrictExplorer3D.tsx`, `GeographicControls.tsx` | **PASS** |
| Model 01 Ignition ML | `backend/predictive/model_01_ignition.py` | `/api/model01/predict`, `/evaluation` | `AIPredictionsView.tsx`, `SystemHealthView.tsx` | **PASS** |
| Model 02 Spread Forecast | `backend/predictive/model_02_spread.py` | `/api/model02/forecast`, `/evaluation` | `AIPredictionsView.tsx` | **PASS** |
| Model 03 Fire Behaviour | `backend/predictive/model_03_behaviour.py` | `/api/model03/behaviour`, `/evaluation` | `AIPredictionsView.tsx` | **PASS** |
| Model 04 Fire Impact | `backend/predictive/model_04_impact.py` | `/api/model04/impact`, `/evaluation` | `OverviewView.tsx`, `AIPredictionsView.tsx` | **PASS** |
| Model 05 Resource MILP | `backend/predictive/model_05_optimisation.py` | `/api/model05/recommend`, `/evaluation` | `ResourceOpsView.tsx`, `CompareView.tsx` | **PASS** |
| Model 06 Fuel Condition | `backend/predictive/model_06_vegetation.py` | `/api/model06/fuel-condition`, `/evaluation` | `EnvironmentalView.tsx` | **PASS** |
| Model 07 Smoke Plume | `backend/predictive/model_07_smoke.py` | `/api/model07/smoke`, `/evaluation` | `HazardsView.tsx` | **PASS** |
| Model 08 Incident Verify | `backend/predictive/model_08_detection.py` | `/api/model08/incidents`, `/ingest`, `/verify` | `IncidentsView.tsx` | **PASS** |
| Model 09 Evacuation Risk | `backend/predictive/model_09_evacuation.py` | `/api/model09/routes`, `/evaluation` | `HazardsView.tsx` | **PASS** |
| Model 10 FIRELINE ALERT | `FIRELINE-ALERT/backend/app/main.py` | `http://127.0.0.1:8010/*` | `SystemHealthView.tsx` (status entry) | **PASS (Backend) / BLOCKED (APK)** |
| Model 11 XAI & Uncertainty | `backend/predictive/model_11_xai.py` | `/api/model11/explain`, `/evaluation` | `App.tsx`, `AIPredictionsView.tsx`, `SystemHealthView.tsx` | **PASS** |
| Model 12 Post-Fire dNBR | `backend/predictive/model_12_recovery.py` | `/api/model12/postfire`, `/evaluation` | `HazardsView.tsx` | **PASS** |
