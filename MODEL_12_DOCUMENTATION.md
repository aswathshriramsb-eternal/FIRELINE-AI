# MODEL 12 — Post-Fire Damage & Ecological Recovery AI Documentation

**Module:** `backend/predictive/model_12_recovery.py`  
**Evaluation & Sample Outputs:** `outputs/models/model_12_evaluation.json`, `outputs/models/model_12_postfire_sample.json`  
**API Endpoints:** `GET /api/model12/postfire`, `GET /api/model12/evaluation`

> **Disclaimer:** Exploratory post-fire damage & ecological recovery estimate — exact ecosystem recovery cannot be predicted without multi-year post-fire field and satellite observations.

---

## 1. Spectral Preprocessing & USGS Burn Severity
- **NBR & dNBR (`compute_nbr`, `classify_usgs_dnbr`):**
  $$\text{NBR} = \frac{\text{NIR} - \text{SWIR2}}{\text{NIR} + \text{SWIR2}}, \quad \text{dNBR} = \text{NBR}_{\text{pre}} - \text{NBR}_{\text{post}}, \quad \Delta\text{NDVI} = \text{NDVI}_{\text{post}} - \text{NDVI}_{\text{pre}}$$
  with Sentinel-2 SCL cloud/shadow masking (`apply_scl_cloud_mask`).
- **USGS Key & Benson (2006) Severity Thresholds:** `UNBURNED` (`< 0.10`), `LOW_SEVERITY` (`0.10–0.26`), `MODERATE_LOW` (`0.27–0.43`), `MODERATE_HIGH` (`0.44–0.65`), `HIGH_SEVERITY` (`>= 0.66`).
- **Offline Simulation Fallback:** When a real pre/post Sentinel-2/Landsat pair (`sentinel2_pre_post.npz`) is absent, `dNBR` and `delta_NDVI` are estimated from simulation fuel loss (`1 - fuel_availability / base_fuel`) and `vegetation_density`, explicitly flagged as `data_quality = "simulation_fuel_loss_proxy (no pre/post Sentinel-2 pair)"`.

---

## 2. Validation & Sample Results (`outputs/models/model_12_evaluation.json`)
- **Sample Nilgiris 8-Step Simulation:**
  - `affected_area_ha = 31.0 ha`, `mean_dnbr_affected = 0.332`, `mean_delta_ndvi_affected = -0.183`
  - `severity_distribution`: `UNBURNED = 4,065`, `LOW_SEVERITY = 11`, `MODERATE_LOW = 15`, `MODERATE_HIGH = 5`, `HIGH_SEVERITY = 0`.
  - **Ecological Zones:** `dense_forest` (`22.0 ha` affected, `mean_recovery_trend = 0.126` slowest), `mixed_forest` (`4.0 ha` affected, `0.202`), `grassland` (`5.0 ha` affected, `0.361` fastest).
- **Tests:** `python -m pytest backend/tests/test_model_12_recovery.py -v` — **PASS** (`2 passed in 43.05s`).
