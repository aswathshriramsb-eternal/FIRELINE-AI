# FIRELINE AI — Model Implementation Status (`MODEL_IMPLEMENTATION_STATUS.md`)

**Date:** 2026-12-19  
**Source of Truth:** `GET /api/models/status` (`backend/predictive/status_registry.py`)

| # | Model | Method Type | Implementation | Training Status | Artefact Status | Inference Status | Scientific Validation |
|---|---|---|---|---|---|---|---|
| **01** | Fire Ignition Risk AI | Supervised ML (`RandomForest`, `HGB`, `LogReg`) + Heuristic | `IMPLEMENTED` | `TRAINED (SYNTHETIC DEMO LABELS)` | `MODEL LOADED` (`model_01_ignition.joblib`) | `INFERENCE VERIFIED` (`v1.1.0`) | `VALIDATION INCOMPLETE` (no real Nilgiris FIRMS labels) |
| **02** | Wildfire Spread Forecasting AI | Hybrid Physics Ensemble + `HistGradientBoosting` | `IMPLEMENTED` | `TRAINED (SYNTHETIC TRAJECTORIES)` | `MODEL LOADED` (`model_02_spread.joblib`) | `INFERENCE VERIFIED` (`v1.1.0`) | `VALIDATION INCOMPLETE` (wind-shift sim rollouts) |
| **03** | Fire Behaviour & Intensity | Physics (`Byram 1959`) | `IMPLEMENTED` | `N/A (PHYSICS MODEL)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **04** | Fire Impact Assessment | Geospatial Overlay (`EPSG:32643`) | `IMPLEMENTED` | `N/A (GEOSPATIAL OVERLAY)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **05** | Resource Optimisation AI | MILP / Hungarian Solver | `IMPLEMENTED` | `N/A (OPTIMISATION SOLVER)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATED (SIMULATION BENCHMARK)` |
| **06** | Vegetation & Fuel Condition | Spectral/VPD Index Estimator | `IMPLEMENTED` | `DATA MISSING` (no live Sentinel-2 / fuel labels) | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **07** | Smoke Dispersion Proxy | Gaussian Plume Estimate | `IMPLEMENTED` | `N/A (ATMOSPHERIC PLUME)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **08** | Fire Detection & Verification | 5-State Rule Machine | `IMPLEMENTED` | `N/A (RULE STATE MACHINE)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **09** | Evacuation Route Risk | Dijkstra Graph Exposure | `IMPLEMENTED` | `N/A (GRAPH ROUTING)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
| **10** | Communication Resilience | FastAPI + SQLite + WS (`FIRELINE-ALERT`) | `IMPLEMENTED` | `N/A (OPERATIONAL SUBSYSTEM)` | `N/A (SQLITE & WS QUEUE)` | `INFERENCE VERIFIED` | `VALIDATED (BACKEND) / APK BLOCKED ON HOST` |
| **11** | Explainable AI & Uncertainty | Permutation + Local Perturbation | `IMPLEMENTED` | `N/A (XAI DIAGNOSTIC)` | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATED (CALIBRATION DIAGNOSTICS)` |
| **12** | Post-Fire Damage & Recovery | USGS `dNBR` Proxy | `IMPLEMENTED` | `DATA MISSING` (no multi-year imagery) | `EVALUATION ARTEFACT AVAILABLE` | `INFERENCE VERIFIED` | `VALIDATION INCOMPLETE` |
