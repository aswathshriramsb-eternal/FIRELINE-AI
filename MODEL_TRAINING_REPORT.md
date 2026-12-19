# FIRELINE AI — Model Training Report (`MODEL_TRAINING_REPORT.md`)

**Evaluation Scope:** Supervised ML (`Model 01`) and Hybrid Physics+ML (`Model 02`). Models 03–12 are deterministic physics, optimisation, rule, index, or software subsystems where supervised training would be inappropriate or lacks multi-year field data.

---

## 1. Model 01 — Fire Ignition Risk (`train_model_01.py` → `model_01_ignition.joblib`)
- **Validation Scheme:** 4-fold `GroupKFold` over `16×16` spatial blocks (prevents spatial leakage); `3,770` flammable samples, `499` synthetic positives (`base_rate = 0.1324`).
- **Label Provenance:** Synthetic demonstration labels (`real_world_accuracy_claimed: false`).
- **Spatial-Block CV Results (`outputs/models/model_01_evaluation.json`):**
  - `logistic_regression`: ROC-AUC `0.6249`, PR-AUC `0.1815`, Brier `0.1131`, F1 `0.2469`
  - `random_forest` (**Selected**): ROC-AUC `0.6443`, PR-AUC `0.2117`, Brier `0.1113`, F1 `0.2843`
  - `hist_gradient_boosting`: ROC-AUC `0.6255`, PR-AUC `0.2063`, Brier `0.1128`, F1 `0.2788`
  - `heuristic_baseline`: ROC-AUC `0.6078`, PR-AUC `0.2018`, Brier `0.1973`, F1 `0.2691`

## 2. Model 02 — Wildfire Spread Forecasting (`train_model_02.py` → `model_02_spread.joblib`)
- **Validation Design:** Disjoint scenario/ignition/seed simulation trajectories with `wind_shift` weather on held-out cases (`real_world_accuracy_claimed: false`).
- **Observed Cross-Horizon IoU (`outputs/models/model_02_evaluation.json`):**
  - `10min`: Persistence `0.8132`, Physics Ensemble `0.7678`, Hybrid Physics+ML `0.7250`
  - `20min`: Persistence `0.6111`, Physics Ensemble `0.7044`, Hybrid Physics+ML `0.6120`
  - `30min`: Persistence `0.4674`, Physics Ensemble `0.6949`, Hybrid Physics+ML `0.5411`
