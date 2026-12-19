# FIRELINE AI — Step 8: Performance Optimisation & Quality Control Report

## 1. Architecture Audit & Key Findings

- **Backend (`backend/api/main.py` + `core/` + `geospatial/` + `predictive/`):**
  - Single-source-of-truth `SESSION` (`TwinSession`) + `BASE_FOREST` + `TIMELINE` + `RISK_MODEL` + `PREDICTIVE_AI`.
  - **Bottleneck found & fixed:** `/api/district/overview` previously re-read and parsed `district_overview.json` (~1.7–1.9 MB) from disk on every request (`52.89 ms` avg). Replaced with an in-memory byte cache (`_DISTRICT_OVERVIEW_BYTES`), reducing latency to **`6.92–8.97 ms` avg**.
  - **GZip check:** Tested `GZipMiddleware(minimum_size=1024)` and reverted it after benchmarking showed localhost CPU compression overhead (`52.89 ms` → `388.79 ms`) outweighed localhost wire savings.
- **Frontend (`frontend/src/`):**
  - **Bottleneck found & fixed:** Single monolithic `6,276.88 kB` (`1,864.38 kB` gzip) JS bundle eagerly parsed Plotly (`4.84 MB`) on initial load. Added Vite `manualChunks` (`vendor-react`, `vendor-three`, `vendor-plotly`) + `React.lazy` / `<Suspense>` for `DistrictExplorer3D`, `AIPredictionsView`, `AnalyticsPanel`, and `CompareView`.
  - **3D Draw-Call Optimisation (`DistrictExplorer3D.tsx`):** Merged `1,400+` individual `<Line>` road/waterway objects into **4 `THREE.LineSegments`** draw calls (`MergedLineLayer` with `.dispose()`) and merged `305` individual accommodation meshes into **1 `THREE.InstancedMesh`** (`AccommodationsInstanced`, `frustumCulled={false}` + `computeBoundingSphere()`).
  - **Visual & Layout Fixes:** Fixed `<canvas>` container height (`h-[500px]` / `h-[540px]`) so viewports never collapse to `150 px` on tab switches; removed `distanceFactor` from town `<Html>` labels so Local LOD labels stay compact (`~20.6 px` height); debounced `/api/district/local` (`300 ms`) and feature search (`150 ms`).

---

## 2. Measured Before-and-After Benchmarks

### Backend API (`5`-run averages via `TestClient`, identical machine)
*(Machine-readable log: [step8_qa_benchmark_report.json](file:///d:/OneDrive/Documents/fireline/outputs/step8_qa_benchmark_report.json))*

| Endpoint | Before (min / avg) | After (min / avg) |
|---|---:|---:|
| `GET /api/district/overview` | `49.89 ms` / `52.89 ms` | **`6.64 ms` / `6.92 ms`** *(latest run)* |
| `GET /api/state?include_static=true` | `11.12 ms` / `18.79 ms` | **`14.11 ms` / `15.66 ms`** |
| `GET /api/cell?y=32&x=32` | `5.01 ms` / `6.43 ms` | `7.65 ms` / `8.42 ms` |
| `POST /api/step (1 step)` | `7.86 ms` / `15.08 ms` | `19.87 ms` / `43.16 ms` |
| `GET /api/predict?horizon=12` | `6.89 ms` / `18.57 ms` | `10.05 ms` / `31.36 ms` |

### Frontend Bundle (`npm run build`)
- **Before:** 1 chunk `6,276.88 kB` (`1,864.38 kB` gzip).
- **After:** Initial entry **`107.39 kB`** (`29.98 kB` gzip) + `vendor-react` **`23.65 kB`** (`6.98 kB` gzip) + `vendor-three` **`1,195.25 kB`** (`330.88 kB` gzip); `vendor-plotly` (**`4,842.90 kB`**, `1,468.65 kB` gzip) lazy-loaded on demand.

### Live Browser Load Timings (`http://127.0.0.1:8005`)
- Cold initial load (`Simulation Twin`): `1,261 ms` (`320 ms` reload).
- Lazy tab switches: `AI Predictions` `667 ms`, `Analytics` `479 ms`, `Compare Strategies` `1,075 ms`, `Nilgiris District` `1,097–1,697 ms`.

---

## 3. Automated & Live Validation Matrix

| Category | Check | Status |
|---|---|---|
| **Geographical** | `EPSG:32643 ↔ EPSG:4326` round-trip `< 0.001 m` | **PASS** (`test_step8_qa_bench.py`) |
| **Geographical** | District overview (`171×116 @ 500 m`, boundary polygon, 0 NaNs) | **PASS** (`test_step8_qa_bench.py`) |
| **Simulation** | `64×64` (`4,096` cells), `100 m`, `10 min` step, `burned_ha` math | **PASS** (`test_step7_integration.py`, `test_step8_qa_bench.py`) |
| **Simulation** | Deterministic reproducibility (`seed=7`, `seed=42`) | **PASS** (`test_step7_integration.py`, `test_step8_qa_bench.py`) |
| **Multi-Agent** | Unit statuses, capacity, cooldown, travel distance, geo coords | **PASS** (`test_step7_integration.py`, `test_step8_qa_bench.py`) |
| **Failure Recovery** | HTTP `400` / `422` on invalid cell, dataset, strategy, coordinates | **PASS** (`test_step8_qa_bench.py`) |
| **Frontend / 3D** | Canvas height stability (`918.4 × 718.4 px`), instanced marker picking (`St. Margarets Holiday Home`), compact Local LOD labels (`20.6 px`), 0 console/WebGL/HTTP errors | **PASS** (Live browser QA) |
| **Telemetry** | Continuous runtime FPS & JS heap (`performance.memory`) | **NOT TESTED** *(browser sandbox prohibits `page.evaluate`; inspect via Chrome DevTools Performance/Memory panels)* |
