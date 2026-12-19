# MODEL 06 — Vegetation & Fuel Condition Prediction AI Documentation

**Module:** `backend/predictive/model_06_vegetation.py`  
**Core Vegetation Processor:** `backend/geospatial/vegetation_processor.py`  
**Outputs:** `outputs/models/model_06_fuel_condition.json`, `outputs/models/model_06_evaluation.json`  
**API Endpoints:** `GET /api/model06/fuel-condition`, `GET /api/model06/evaluation`

---

## 1. Data Sources & Spectral Preprocessing
- **ESA WorldCover 2021 v200 (`10 m`):** Cached locally for the Ooty–Coonoor `64 × 64` (`100 m`) grid, aggregated into fractional canopy/shrub/grass cover (`vegetation_density`) and fuel classes (`0..5`).
- **Copernicus DEM GLO-30 (`30 m`) + Open-Meteo:** Provides elevation-lapse cell temperature (`T_cell`) and relative humidity for Vapour Pressure Deficit (`VPD`) estimation.
- **Sentinel-2 Level-2A Preprocessing (`apply_scl_cloud_mask`, `compute_ndvi`, `compute_ndmi`):** Masks invalid/cloud/shadow SCL classes (`{0, 1, 3, 8, 9, 10, 11}`) and computes NaN-safe `NDVI = (NIR - Red)/(NIR + Red)` and `NDMI = (NIR - SWIR)/(NIR + SWIR)` when optional local Sentinel-2 bands (`sentinel2_bands.npz`) are supplied.
- **ML Decision:** Because no field-sampled Live Fuel Moisture Content (LFMC) ground-truth labels exist, a **transparent index-based estimation system** is used. NDVI/NDMI and VPD are explicitly documented as relative dryness indicators, **not** direct measurements of combustible fuel moisture.

---

## 2. Generated 64×64 Outputs & Evaluation (`outputs/models/model_06_evaluation.json`)
- **Maps:** `vegetation_condition_map`, `fuel_availability_map`, `fuel_dryness_map`, `fuel_classification_raster`, `data_quality_uncertainty_map`.
- **Nilgiris Study Area Summary (`hot_dry` `35 °C / 20% RH` vs `cool_humid` `16 °C / 75% RH`):**
  - `mean_vegetation_condition = 0.713`, `mean_fuel_availability = 0.572`
  - `mean_fuel_dryness`: rises from `0.359` (`0` cells `>= 0.6`) in cool/humid conditions to `0.558` (`581` cells `>= 0.6`) in hot/dry conditions.
  - `sentinel2_status`: `local_scene_present = false` (reproducible offline fallback using ESA WorldCover 2021 + VPD/moisture index; `mean_uncertainty = 0.414`).
  - `fuel_class_counts`: `dense_timber_litter = 1,922`, `light_grass_crop = 983`, `mixed_forest_fuel = 753`, `urban_interface_fuel = 437`, `non_flammable = 1`.

---

## 3. Verification
- `python -m pytest backend/tests/test_model_06_vegetation.py -v`: **PASS** (`2 passed in 8.43s`).
