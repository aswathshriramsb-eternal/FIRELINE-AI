# FIRELINE AI — Model Inference Test Report (`MODEL_INFERENCE_TEST_REPORT.md`)

**Test Date:** 2026-12-19  
**Automated Suite:** `python -m pytest backend/tests FIRELINE-ALERT/backend/tests -q` → **26 passed, 1 warning in 73.19s**

---

## 1. Inference Hardening & Verified Test Cases
- **Model 01 (`test_model_01_ignition.py`):**
  - Verified `model_01_ignition.joblib` schema validation, `model_version == "1.1.0"`, and `artifact_loaded == True`.
  - **NaN Sanitization Bug Caught & Fixed:** Initial test injecting `np.nan` into `forest.moisture[10, 10]` exposed NaN propagation through `_heuristic_score` blending; repaired in `model_01_ignition.py` so `sanitized_feature_count >= 1` and 100% of output `risk_scores` are finite and reproducible (`out["risk_scores"] == out2["risk_scores"]`).
  - Verified `ValueError` raised on negative wind speed (`-2.0 m/s`).
  - Verified `GET /api/models/status` returns all 12 models with `real_world_validated: false`.
- **Model 02 (`test_model_02_spread.py`):**
  - Verified `model_02_spread.joblib` load (`model_version == "1.1.0"`), finite forecast grids after injecting `np.nan` moisture, and `ValueError` on `NaN` weather input.

## 2. Live Browser & API Inference Verification (`http://127.0.0.1:8005/`)
- `GET /api/model01/predict`: HTTP `200`, `481 ms` live probe in `System & Models`; rendered `LOADED v1.1.0`, `random_forest`, `real_env_synthetic_label_transfer`, and top explainable cells inside `AI Intelligence`.
- `GET /api/model02/forecast?horizon_min=120&rollouts=6`: HTTP `200`; rendered `LOADED v1.1.0` (`Pred. Area: 7 ha`, `Perimeter: 700 m`, `Direction: 132.6°`).
