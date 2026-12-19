# FIRELINE AI — AI Model Portfolio Audit (Models 01–12)

| # | Model | Status | Offline | Saved Artifact | Key Notes & Limitations |
|---|---|---|---|---|---|
| **01** | Fire Ignition Risk Prediction AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_01_ignition.joblib` | RF selected (`PR-AUC=0.2117`, `ROC-AUC=0.6443`, `Brier=0.1113`) over 4-fold spatial-block CV; trained on synthetic `history.csv` labels (`real_world_accuracy_claimed=false`). |
| **02** | Wildfire Spread Forecasting AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_02_spread.joblib` | Physics Ensemble (`IoU=0.6949` at 30m, `0.6595` at 60m) vs Persistence (`0.4674`/`0.3038`) & Hybrid ML; DL omitted (no Torch/TF or real perimeter sequences). |
| **03** | Fire Behaviour & Intensity Prediction | **IMPLEMENTED AND VERIFIED** | Yes | `model_03_evaluation.json` | Deterministic Byram (1959) $I_B = H w_c R$; ML correction omitted (no measured `kW/m` labels); not Rothermel. |
| **04** | Fire Impact Assessment AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_04_impact_sample.json` | Traceable OSM places (`26`), accommodations (`25`), WorldCover regions (`98`); hospitals/schools unavailable (not invented). |
| **05** | Firefighting Resource Optimisation AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_05_evaluation.json` | Deterministic MILP (`scipy.optimize.milp`) + Hungarian vs nearest-unit baseline; simulation decision-support prototype only. |
| **06** | Vegetation & Fuel Condition Prediction AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_06_fuel_condition.json` | Transparent WorldCover + VPD index (plus SCL/NDVI/NDMI pipeline); no LFMC labels for ML. |
| **07** | Smoke Dispersion & Air Quality AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_07_smoke_sample.json` | Simplified Gaussian plume vs advection baseline; missing PBLH/radiosonde/PM2.5; not an AQI health forecast. |
| **08** | Fire Detection & Incident Verification AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_08_evaluation.json` | Deduplication, 1 km clustering, 5-state machine; never auto-confirms satellite hotspots. |
| **09** | Evacuation Risk & Route Assessment AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_09_routes_sample.json` | Dijkstra over 42 OSM road segments; never labels any route `"SAFE"`. |
| **10** | Communication Resilience & Alert Intelligence | **IMPLEMENTED AND VERIFIED** *(Backend)* / **PARTIALLY VERIFIED** *(Android)* | Local Wi-Fi | `FIRELINE-ALERT/backend` | FastAPI + SQLite store-and-forward queue, retries, WS, `X-API-Key` verified; Android APK/device untested (no SDK on host). |
| **11** | Explainable AI & Uncertainty Prediction | **IMPLEMENTED AND VERIFIED** | Yes | `model_11_xai_sample.json` | Permutation importance + perturbation sensitivity (`shap` absent), RF/HGB disagreement, 5 missing-data warnings. |
| **12** | Post-Fire Damage & Ecological Recovery AI | **IMPLEMENTED AND VERIFIED** | Yes | `model_12_postfire_sample.json` | USGS dNBR/NBR + simulation fuel-loss proxy; exploratory recovery only. |
