# FIRELINE AI — ML & Hybrid Intelligence Documentation (`ML_MODEL_DOCUMENTATION.md`)

Complete portfolio of Models `01`–`12` (see `GET /api/models/status` for live runtime inspection):

- **Model 01 · Fire Ignition Risk (`v1.1.0`, Supervised ML + Heuristic):** `RandomForest` selected over `HistGradientBoosting` & `LogisticRegression` on 4-fold `16×16` spatial-block `GroupKFold` (`PR-AUC 0.2117`, `ROC-AUC 0.6443`, `Brier 0.1113`; synthetic demonstration labels; elevates uncertainty to `real_env_synthetic_label_transfer` on Nilgiris). Sanitizes NaN inputs via training medians and rejects invalid weather bounds (`HTTP 422`).
- **Model 02 · Wildfire Spread Forecasting (`v1.1.0`, Hybrid Physics + `HGB`):** Combines physics Monte Carlo ensemble with a `HistGradientBoostingClassifier` over 13 spatial/weather/horizon features across `10 / 20 / 30 / 60 min` horizons.
- **Model 03 · Fire Behaviour & Intensity (`v1.0.0`):** Deterministic `Byram (1959)` fireline intensity (`kW/m`), rate of spread (`m/min`), and flame length (`m`).
- **Model 04 · Fire Impact (`v1.0.0`):** Geospatial intersection (`EPSG:32643`) with settlements and assets.
- **Model 05 · Resource Optimisation (`v1.0.0`):** `scipy.optimize.milp` risk-aware dispatch solver using straight-line travel distances.
- **Model 06 · Vegetation & Fuel Condition (`v1.0.0`):** WorldCover + VPD/RH dryness index proxy.
- **Model 07 · Smoke Dispersion (`v1.0.0`):** Simplified 2D Gaussian plume & advection proxy (`is_measured_aqi=false`).
- **Model 08 · Detection & Verification (`v1.0.0`):** Spatial clustering & 5-state incident verifier (`[DEMO / SIMULATION]` tagged explicitly).
- **Model 09 · Evacuation Route Risk (`v1.0.0`):** Dijkstra exposure over `42` cached OSM road segments (planning only).
- **Model 10 · FIRELINE ALERT (`v1.1.0`):** Standalone FastAPI + SQLite + WebSocket early-warning backend & Android app.
- **Model 11 · Explainable AI & Uncertainty (`v1.0.0`):** Permutation importance, local perturbation factors, ensemble disagreement, and calibration summaries.
- **Model 12 · Post-Fire Damage & Recovery (`v1.0.0`):** Exploratory USGS `dNBR` burn severity proxy.
