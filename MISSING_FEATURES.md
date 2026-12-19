# FIRELINE AI — Missing & Pending Features Audit

The following gaps were identified relative to the Master Development Prompt:

1. **Phase 5B — Satellite Fire Detection (NASA FIRMS):** `dataset_inventory.json` records NASA FIRMS as `not_downloaded_api_key_required`. Needed: an optional offline-safe CSV/JSON importer & status endpoint that displays available satellite detections with timestamps (distinct from simulated ignitions) or reports missing `MAP_KEY` without fabricating detections.
2. **Phase 5C — Smoke Dispersion Estimation:** Needed: a documented wind-advected smoke plume concentration estimate derived from active burning cells, fire intensity, and wind vector, explicitly labelled as an estimate.
3. **Phase 5E/F — Evacuation Planning Support:** Needed: a demonstration-level module identifying exposed settlements from OSM data, nearest road accessibility, and alternative route estimates (explicitly marked as planning estimates).
4. **Phase 5G — Water-Resource Intelligence:** Needed: distance & accessibility analysis from active/predicted fire cells to mapped OSM water bodies (`nilgiris_water_raw.json`), explicitly noting suitability/accessibility caveats.
5. **Phase 5H — Firebreak Effectiveness Simulator:** Needed: API endpoint to apply hypothetical firebreak cells/lines and compare baseline vs. firebreak burned area under identical seeds.
6. **Phase 5I — Monte Carlo Uncertainty Endpoint:** Needed: multi-run perturbed-weather ensemble returning mean/std/p10/p90 burned area and cell-level exposure probability map.
7. **Phase 9 — FIRELINE AI -> FIRELINE ALERT Emitter:** Needed: an optional REST emitter endpoint in `FIRELINE AI` that formats qualifying simulation incidents into the 12-field `FIRELINE ALERT` payload and posts to a user-configured `FIRELINE_ALERT_URL`.
8. **Historical Nilgiris Calibration:** Time-stamped historical Nilgiris wildfire perimeters are not yet available locally for independent IoU/ROS calibration.
