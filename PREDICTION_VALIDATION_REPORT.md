# FIRELINE AI — Prediction & Simulation Validation Report (`PREDICTION_VALIDATION_REPORT.md`)

1. **Automated Python Test Suites (`python -m pytest backend/tests FIRELINE-ALERT/backend/tests -q`):**
   - **26 passed, 1 warning in 15.02s** (`24` core simulation, geospatial, and ML tests + `2` FIRELINE ALERT backend tests).
2. **Model 01 Ignition Cross-Validation (`outputs/models/model_01_evaluation.json`):**
   - 4-fold `16×16` Spatial-Block CV on `3,770` flammable synthetic samples (`499` positives): `RandomForest` `ROC-AUC 0.6443`, `PR-AUC 0.2117`, `Brier 0.1113`, `F1 0.2843`; `LogisticRegression` `ROC-AUC 0.6249`, `PR-AUC 0.1815`; Heuristic baseline `ROC-AUC 0.6078`, `Brier 0.1973`.
3. **Model 02 Spread Trajectory Validation (`outputs/models/model_02_evaluation.json`):**
   - Held-out `wind_shift` evaluation (`Persistence` vs `Physics Ensemble` vs `Hybrid Physics+ML`): At `20 min`, Physics Ensemble achieves `IoU 0.7044` (`F1 0.8229`, `arrival_time_mae_min 6.2`) vs Persistence `0.6111`; at `30 min`, `0.6949` vs `0.4674`.
4. **Fire Physics Validation (`SIMULATION_VALIDATION_REPORT.md`):**
   - **Gates A–F** verified environmental bounds (`0` NaNs), wind speed/direction sensitivity, `15°` uphill vs flat acceleration, `MEXT=40%` moisture extinction, fuel mass balance error `0.0002`, and deterministic seed replay.
5. **Containment Strategy Paired Benchmark (`outputs/results.md`):**
   - 20-seed paired comparison (`Baseline` vs `Optimised`): **69.8% less burned area** (`1021.75` → `308.3 ha`, `p = 0.0005`), **51.4% fewer steps**, and **51.0% less travel** (nominal); **76.0% less burned area** (`p = 0.0`) under stress.
