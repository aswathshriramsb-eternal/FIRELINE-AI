# MODEL 08 — Fire Detection & Incident Verification AI Documentation

**Module:** `backend/predictive/model_08_detection.py`  
**Evaluation Artifact:** `outputs/models/model_08_evaluation.json`  
**API Endpoints:** `GET /api/model08/incidents`, `POST /api/model08/ingest`, `POST /api/model08/incidents/{incident_id}/verify`, `GET /api/model08/evaluation`

---

## 1. Data Sources & Offline Operation
- **NASA FIRMS (MODIS / VIIRS):** Supported via offline CSV import (`data/raw/nilgiris/firms_detections.csv`) with `normalize_confidence()` mapping VIIRS `'l'/'n'/'h'` and MODIS `0..100` to `[0, 1]`. When absent, no fake satellite hotspots are generated.
- **Manually Submitted / Demo Incidents:** Supported via `POST /api/model08/ingest`, strictly preserving `is_simulation = True`.

---

## 2. Detection Processing & Verification State Machine
1. **Deduplication:** Rejects duplicate detections from the same source within `150 m` and `15 minutes` (`900 s`).
2. **Spatial Clustering:** Connected-component clustering within `1,000 m` Haversine radius, assigning deterministic `incident_id` (`INC-<lat_mdeg>_<lon_mdeg>`).
3. **Temporal Freshness:** Computes `freshness_hours` and flags `is_stale = True` when `> 24.0 hours`.
4. **Verification States:**
   - `UNVERIFIED` (single low-confidence `< 0.50` detection)
   - `POTENTIAL_DETECTION` (single `>= 0.50` detection)
   - `CORROBORATED_DETECTION` (`>= 2` independent sensors/sources or repeated high-confidence detections)
   - `CONFIRMED_BY_AUTHORISED_SOURCE` (only via explicit authorised verification endpoint)
   - `RESOLVED` (explicit resolution)
   - **Rule:** Satellite hotspots are **never** automatically promoted to `CONFIRMED_BY_AUTHORISED_SOURCE`.

---

## 3. Validation & Test Results (`outputs/models/model_08_evaluation.json`)
- **Deduplication & Clustering:** `5` raw detections (including 1 duplicate) -> `4` deduplicated detections -> `3` clustered incidents (`CORROBORATED_DETECTION`, `UNVERIFIED`, `POTENTIAL_DETECTION`), `auto_confirmed_count = 0`.
- **Tests:** `python -m pytest backend/tests/test_model_08_detection.py -v` — **PASS** (`2 passed in 8.38s`).
