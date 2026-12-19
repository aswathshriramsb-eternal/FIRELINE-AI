# FIRELINE AI — Final Test & Performance Report

## 1. Automated Backend & Integration Tests

| Suite | Command | Result | Details |
|---|---|---|---|
| **Stage 1 Env Grid** | `python backend/tests/test_stage1_env_grid.py` | **PASS** | `4,096` cells, `0` invalid/out-of-range, `0.0°` slope error |
| **Stage 3 Predictive AI** | `python backend/tests/test_stage3_predictive.py` | **PASS** | Spatial-block CV, 4-horizon hindcast, strict fire-cell exclusion |
| **Step 7 Integration (13 checks)** | `python backend/tests/test_step7_integration.py` | **PASS** | `13/13` checks on real Nilgiris (`EPSG:32643`, burned area, agents, reproducibility) |
| **Step 8 QA & Benchmark** | `python backend/tests/test_step8_qa_bench.py` | **PASS** | Geo, Sim, Agent, Failure Recovery (`400`/`422`), and API benchmarks |

## 2. Measured Performance Summary

- `GET /api/district/overview`: `52.89 ms` avg → **`6.92–8.97 ms` avg** (in-memory byte cache).
- `GET /api/state?include_static=true`: `18.79 ms` avg → **`11.74–15.66 ms` avg**.
- **Frontend Bundle (`npm run build`):** `0` TypeScript/Vite errors; split from `6.27 MB` single chunk into **`107.39 kB`** initial app + lazy-loaded `vendor-plotly` (`4.84 MB`).
- **Live Browser QA (`http://127.0.0.1:8005`):** `0` JS console errors, `0` WebGL errors, `0` HTTP 4xx/5xx failures; stable `918.4 × 718.4 px` canvas; instanced accommodation picking (`St. Margarets Holiday Home`, `OSM #371433210`).

## 3. Not Tested / Known Limitations
- **Continuous client FPS & JS heap profiler trace:** `NOT TESTED` inside the sandboxed browser runner (prohibits `page.evaluate`); verify manually via Chrome DevTools Performance/Memory panels.
- **Offline Local LOD:** Uncached Overpass building queries require internet; all district overview, `30 m` DEM, `20 m` WorldCover, and visited local caches run offline.
