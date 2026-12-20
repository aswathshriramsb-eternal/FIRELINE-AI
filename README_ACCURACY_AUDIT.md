# FIRELINE AI — README Accuracy Audit (`README_ACCURACY_AUDIT.md`)

**Audit Date:** 2026-12-20  
**Scope:** Verification of every technical claim, file path, setup command, dataset description, model metric, and test outcome documented in [README.md](file:///d:/OneDrive/Documents/fireline/README.md).

---

## 1. Repository Fact Checks

| README Claim / Section | Verified Repository Evidence | Result |
|---|---|---|
| **64×64 grid, 100 m cell, 6.4×6.4 km, 10-min step (`144` steps)** | [backend/core/config.py](file:///d:/OneDrive/Documents/fireline/backend/core/config.py#L6-L15) (`GRID_SIZE=64`, `CELL_SIZE_M=100`, `STEP_MINUTES=10`, `HORIZON_STEPS=144`) | **Verified** |
| **CA physics constants (`P0=0.30`, `KW=0.13`, `KS=3.0`, `MEXT=40.0%`)** | [backend/core/fire_engine.py](file:///d:/OneDrive/Documents/fireline/backend/core/fire_engine.py#L28-L35) | **Verified** |
| **Fleet composition (`3` engines, `2` crews, `1` heli) & strategies** | [backend/core/agents.py](file:///d:/OneDrive/Documents/fireline/backend/core/agents.py#L16-L23) & [backend/core/compare.py](file:///d:/OneDrive/Documents/fireline/backend/core/compare.py#L24-L28) | **Verified** |
| **Model 01 CV metrics (`RF ROC-AUC 0.6443`, `PR-AUC 0.2117`, `Brier 0.1113`)** | [outputs/models/model_01_evaluation.json](file:///d:/OneDrive/Documents/fireline/outputs/models/model_01_evaluation.json#L44-L51) (`real_world_accuracy_claimed: false`) | **Verified** |
| **Model 02 `60-min` `wind_shift` IoU/F1 metrics** | [outputs/models/model_02_evaluation.json](file:///d:/OneDrive/Documents/fireline/outputs/models/model_02_evaluation.json#L115-L143) | **Verified** |
| **Model 03 Byram (`18,600 kJ/kg`) & non-Rothermel disclaimer** | [backend/predictive/model_03_behaviour.py](file:///d:/OneDrive/Documents/fireline/backend/predictive/model_03_behaviour.py#L11-L34) | **Verified** |
| **Models 04–12 statuses & missing-data disclosures** | [backend/predictive/status_registry.py](file:///d:/OneDrive/Documents/fireline/backend/predictive/status_registry.py#L119-L306) & [model_11_xai.py](file:///d:/OneDrive/Documents/fireline/backend/predictive/model_11_xai.py#L47-L53) | **Verified** |
| **Real Nilgiris datasets (`Copernicus DEM`, `WorldCover`, `OSM`, `Open-Meteo`, `Sentinel-2`, `FIRMS`)** | [data/metadata/dataset_inventory.json](file:///d:/OneDrive/Documents/fireline/data/metadata/dataset_inventory.json) & [sentinel2_sync.py](file:///d:/OneDrive/Documents/fireline/backend/geospatial/sentinel2_sync.py) | **Verified** |
| **Package inventories (`package.json`, `requirements.txt`)** | [frontend/package.json](file:///d:/OneDrive/Documents/fireline/frontend/package.json), [requirements.txt](file:///d:/OneDrive/Documents/fireline/requirements.txt), [FIRELINE-ALERT/backend/requirements.txt](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/requirements.txt) | **Verified** |
| **Omissions disclosed honestly (`PyTorch`, `TensorFlow`, `SHAP`, `GeoPandas` absent; Android SDK/Docker absent on host)** | Directly checked via imports, `Get-Command`, and `model_02` / `model_11` headers | **Verified** |
| **Test counts (`13 passed` subset; `32 passed, 1 failed` in 16-file sweep)** | Executed `pytest` directly in this session (`task-2937`, `task-3176`); legacy failure in `test_model_07_smoke.py` explicitly reported | **Verified** |

---

## 2. Secret & Security Hygiene Check
- Confirmed zero `.env` secrets (`NASA_FIRMS_MAP_KEY`, `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET`, tokens, or service-account JSONs) appear anywhere in `README.md`.
- Confirmed community warning disclaimers (`FIRELINE_PUBLIC_WARNING_AUTHORISED=false`, `[DEMO / SIMULATION]`) and medical/operational safety boundaries are prominently documented in **Section 17 (Responsible Use)**.
