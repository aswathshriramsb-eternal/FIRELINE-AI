# MODEL 04 — Fire Impact Assessment AI Documentation

**Module:** `backend/predictive/model_04_impact.py`  
**Sample & Evaluation Artifacts:** `outputs/models/model_04_impact_sample.json`, `outputs/models/model_04_evaluation.json`  
**API Endpoints:** `GET /api/model04/impact`, `GET /api/model04/evaluation`

---

## 1. Objective & Traceable Asset Sources
Model 04 overlays current and predicted wildfire perimeters onto the `64 × 64` (`100 m`, `EPSG:32643`) grid using traceable local datasets:
- **OpenStreetMap Places (`district_overview.json`):** `26` settlements/places inside the Ooty–Coonoor study bounds.
- **OpenStreetMap Accommodations (`district_overview.json`):** `25` hotels/guest houses/chalets inside the study bounds.
- **ESA WorldCover / Grid Regions (`VulnerableRegionIdentifier`):** `98` grid-derived regions (dense forest stands, built-up settlements, road corridors, command depot).
- **Hospitals & Schools:** Explicitly marked `unavailable_in_cached_osm_extract (not invented)`.

---

## 2. Spatial Overlay & Impact Scoring Separation
- **Coordinate Projection:** `pyproj.Transformer("EPSG:4326", "EPSG:32643")` maps lat/lon onto exact `(row, col)` cells; out-of-bounds coordinates return `None` rather than clamping.
- **Euclidean Distance Transforms:** `scipy.ndimage.distance_transform_edt` computes exact distances (`m`) to current and predicted (`spread_prob >= 0.35`) fire perimeters.
- **Separated Outputs:**
  1. `current_exposure_map` (`[0, 1]`)
  2. `forecast_exposure_map` (`[0, 1]`)
  3. `potential_damage_map` (`[0, 1]`, explicitly labelled as an estimate, never confirmed damage)
  4. `data_uncertainty` (combines source uncertainty + forecast ensemble uncertainty)
  5. `impact_severity_map` (`NONE`, `LOW`, `MODERATE`, `HIGH`, `CRITICAL`)

---

## 3. Sample Run & Verification (`outputs/models/model_04_evaluation.json`)
- **CRS & Boundary Check:** `PASS (EPSG:4326 -> EPSG:32643, out-of-bounds rejected)`
- **Sample Nilgiris Scenario (5 steps):**
  - `current_affected_ha = 15.0 ha`, `forecast_exposed_ha = 43.0 ha`, `exposed_priority_assets_count = 19`
  - Environmental breakdown: `dense_forest` (`14.0 ha` current, `26.0 ha` forecast), `mixed_forest` (`0.0 ha` current, `10.0 ha` forecast), `grassland` (`1.0 ha` current, `7.0 ha` forecast).
- **Tests:** `python -m pytest backend/tests/test_model_04_impact.py -v` — **2 passed in 8.43s**.
