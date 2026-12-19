# MODEL 07 — Smoke Dispersion & Air Quality Prediction AI Documentation

**Module:** `backend/predictive/model_07_smoke.py`  
**Evaluation & Sample Outputs:** `outputs/models/model_07_evaluation.json`, `outputs/models/model_07_smoke_sample.json`  
**API Endpoints:** `GET /api/model07/smoke?horizon_min=30`, `GET /api/model07/evaluation`

> **Disclaimer:** Simplified smoke dispersion estimate — **not** a validated atmospheric chemistry or public-health air-quality model, and distinct from measured AQI observations (`is_measured_aqi = false`).

---

## 1. Models Implemented & Compared
1. **Wind-Driven Advection Baseline (`advection_baseline_grid`):** Downwind cone transport along `wind_to_deg` without lateral Gaussian diffusion or terrain attenuation.
2. **Simplified Terrain-Aware Gaussian Plume (`relative_concentration_grid`):** Combines downwind advection decay, Pasquill-inspired lateral dispersion $\sigma_y(x_{\parallel}) = 95 + k_{\text{stab}} x_{\parallel}$, and terrain ridge-height attenuation $\exp(-\max(0, \Delta z) / 450\;\text{m})$.

---

## 2. Inputs & Missing Atmospheric Variables
- **Available Inputs:** `wind_speed_ms`, `wind_to_deg`, `temp_c`, `humidity_pct`, active `STATE_BURNING` cells, `fire_intensity`, `elevation`, `slope`, and cached OSM places/accommodations (`_load_cached_osm_assets()`).
- **Missing Atmospheric Variables (Explicitly Disclosed):**
  - Planetary Boundary Layer Height (PBLH)
  - Upper-air vertical wind shear / radiosonde profiles
  - Pasquill-Gifford solar insolation & cloud cover
  - Species-specific PM2.5 emission factors & ground AQI monitoring stations

---

## 3. Validation & Benchmark Results (`outputs/models/model_07_evaluation.json`)
- **East Wind (`8.0 m/s @ 90°`, 30 min vs 60 min):**
  - `30 min`: Gaussian `exposed_area_ha = 408.0 ha` vs. Advection baseline `387.0 ha` (`stability_proxy = D_neutral_proxy`).
  - `60 min`: Gaussian `exposed_area_ha = 443.0 ha` vs. Advection baseline `387.0 ha`.
- **North Wind (`8.0 m/s @ 0°`, 30 min):** `exposed_area_ha = 213.0 ha` (reduced due to northern ridge terrain blocking).
- **Tests:** `python -m pytest backend/tests/test_model_07_smoke.py -v` — **PASS** (`2 passed in 8.34s`, verifying downwind > upwind transport, lateral symmetry on flat terrain, horizon scaling, and API endpoints).
