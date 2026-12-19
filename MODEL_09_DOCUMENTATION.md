# MODEL 09 — Evacuation Risk & Route Assessment AI Documentation

**Module:** `backend/predictive/model_09_evacuation.py`  
**Evaluation & Sample Outputs:** `outputs/models/model_09_evaluation.json`, `outputs/models/model_09_routes_sample.json`  
**API Endpoints:** `GET /api/model09/routes`, `GET /api/model09/evaluation`

> **Disclaimer:** For simulation and planning demonstrations only — **not** authoritative public evacuation instructions. No route is ever designated `"SAFE"` or guaranteed passable.

---

## 1. Geospatial Road Network & Exposure Inputs
- **Road Network:** `42` OpenStreetMap road polylines from `data/raw/nilgiris_district/nilgiris_roads_raw.json` projected (`EPSG:4326 -> EPSG:32643`) and rasterized onto the `64 × 64` (`100 m`) study grid.
- **Hazard & Asset Overlays:**
  - Predicted fire perimeter & arrival time (`SpreadForecaster`)
  - Relative smoke exposure (`SmokeDispersionPredictor` / Model 07)
  - Cached OSM settlements & accommodations (`Model 04`)

---

## 2. Route Assessment & Risk Categories
- **Combined Exposure Score (`[0, 1]`):** `0.60 * max(spread_prob, proximity_decay) + 0.40 * smoke_concentration`.
- **Risk Categories (`classify_route_exposure`):**
  - `LOW_OBSERVED_EXPOSURE` (`< 0.25`)
  - `MODERATE_EXPOSURE` (`0.25–0.54`)
  - `HIGH_EXPOSURE_AVOID` (`>= 0.55`)
- **Route Comparison (`_dijkstra_route`):** Compares `shortest_route` (`exposure_weight = 0.0`) vs. `lower_exposure_route` (`exposure_weight = 8.0`) on the OSM road graph, reporting `route_length_km`, `max_exposure`, `mean_exposure`, and `min_distance_to_predicted_fire_m`.

---

## 3. Validation Results (`outputs/models/model_09_evaluation.json`)
- `total_study_segments = 42`
- `affected_segments_count = 3` (in sample Nilgiris 4-step scenario)
- `route_data_completeness = 1.0`
- `route_comparison_available = true`
- `uncertainty_indicator = 0.205`
- **Tests:** `python -m pytest backend/tests/test_model_09_evacuation.py -v` — **PASS** (`2 passed in 8.62s`).
