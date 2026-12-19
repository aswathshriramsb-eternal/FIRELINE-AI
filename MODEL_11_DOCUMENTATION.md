# MODEL 11 — Explainable AI & Uncertainty Prediction Documentation

**Module:** `backend/predictive/model_11_xai.py`  
**Evaluation & Sample Outputs:** `outputs/models/model_11_evaluation.json`, `outputs/models/model_11_xai_sample.json`  
**API Endpoints:** `GET /api/model11/explain?y=32&x=32`, `GET /api/model11/evaluation`

---

## 1. Model Probabilistic vs. Deterministic Audit (`MODEL_TYPE_REGISTRY`)
- **Probabilistic / Ensemble Models:** Model 01 (`RandomForest` / `HistGradientBoosting` / `LogisticRegression`), Model 02 (`SpreadForecaster` Monte Carlo Physics Ensemble + Hybrid ML), Model 04 (carries Model 02 forecast uncertainty).
- **Deterministic / Index-Based Models:** Model 03 (Byram intensity), Model 05 (MILP / Hungarian assignment), Model 06 (WorldCover + VPD index), Model 07 (Gaussian plume + distance uncertainty), Model 08 (spatial clustering & state-machine), Model 09 (Dijkstra route exposure).

---

## 2. Explainability & Uncertainty Separation
- **Global Explanations:** Permutation PR-AUC importance across 4 spatial-block folds (`dist_road_m = 0.0464`, `moisture = 0.01486`, `slope = 0.01247`, `vegetation_density = 0.00672`).
- **Local Cell Explanations (`explain_cell`):** Computes exact median-baseline perturbation probability contributions for all 7 static environmental features at any `(row, col)` cell, plus Random Forest vs. HistGradientBoosting disagreement (`|RF - HGB|`). *(`shap` is not installed, so perturbation sensitivity is used rather than TreeSHAP.)*
- **Strict Separation:** `prediction_probability`, `statistical_uncertainty` (`ignition_uncertainty_map` + `forecast_uncertainty_map`), `calibration_summary` (Brier score), and `data_quality` (5 explicit `missing_data_warnings`) are reported separately and never conflated into fabricated confidence percentages.

---

## 3. Validation Results (`outputs/models/model_11_evaluation.json`)
- **Calibration Comparison (Brier Score):** `random_forest` (`0.1113`) < `hist_gradient_boosting` (`0.1128`) < `logistic_regression` (`0.1131`) < `heuristic_baseline` (`0.1973`).
- **Sample Cell Disagreement (`(28, 28)`):** `0.0051` (`|RF - HGB|`).
- **Missing-Data Warnings:** `5` documented warnings (rainfall, live Sentinel-2 NDVI/NDMI, verified Nilgiris historical ignitions, PBLH/radiosonde/PM2.5, and hospital/school OSM tags).
- **Tests:** `python -m pytest backend/tests/test_model_11_xai.py -v` — **PASS** (`1 passed in 9.72s`, `explanation_consistency = PASS`).
