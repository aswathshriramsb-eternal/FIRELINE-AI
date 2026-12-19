# FIRELINE AI — Simulation Test Results

**Execution Date:** 2026-12-19  
**Test Suites Executed:**
- `backend/tests/validate_fire_physics.py`
- `backend/tests/test_step7_integration.py`
- `backend/tests/test_step8_qa_bench.py`
- `backend/tests/test_step9_acceptance.py`
- Live 3D Browser Verification (`http://127.0.0.1:8005/`)

---

## 1. Step 8 Requirement Classification Matrix

| # | Requirement | Status | Observed Evidence |
|---|---|---|---|
| 1 | Grid dimensions (`64 × 64`, `100 m`) | **PASS** | `f.elevation.shape == (64, 64)` (`4,096` cells) |
| 2 | Environmental input alignment | **PASS** | `VirtualForest.has_invalid_values()` = `0` across all 9 attributes |
| 3 | Wind influence (speed & direction) | **PASS** | `0/5/10/15 m/s` -> `6.67/8.90/10.31/11.80 m/min`; `90° E` vs `0° N` centroid shifts verified |
| 4 | Slope influence (`15°` uphill vs flat) | **PASS** | Uphill East extent `15.0` > flat `12.0` cells; downhill West suppressed to `1.0` cell |
| 5 | Fuel availability & veg density | **PASS** | Dense forest (`0.95`) `123.0 ha` vs sparse forest (`0.30`) `36.0 ha` |
| 6 | Fuel moisture & extinction | **PASS** | `8/18/35/48%` -> `468.0/232.0/6.0/1.0 ha` (`0` spread above `MEXT=40%`) |
| 7 | Fire-state transitions & irreversibility | **PASS** | `STATE_BURNED` cells never reverted across 10-step edge test |
| 8 | Fuel consumption & mass balance | **PASS** | `fuel_balance_error = 0.0` (lab) and `0.0002` (Nilgiris `seed=7`) |
| 9 | Fire extinction (`35%` / `48%` moisture) | **PASS** | Extinguished at step 7 (`35%`) and step 3 (`48%`) |
| 10 | Deterministic reproducibility | **PASS** | `repro_a == repro_b` bit-identical for `seed=7` on Nilgiris `grid.npz` |
| 11 | Burned-area & quantitative metrics | **PASS** | `burned_ha`, `fire_perimeter_m`, `max_spread_distance_m`, `estimated_ros_m_per_min` verified |
| 12 | Boundary conditions (non-wrapping) | **PASS** | East edge `(32, 63)` ignition left column `0` 100% unburned (`east_edge_col0_unburned=True`) |
| 13 | Old vs. Improved model comparison | **PASS** | Nilgiris `116.0 -> 117.0 ha`; Sparse forest `117.0 -> 36.0 ha` |
| 14 | 3D Nilgiris visual & `/api/state` sync | **PASS** | Verified on `http://127.0.0.1:8005/` (Steps 5, 15, and Heatwave Step 3 matched `/api/state` exactly; zero console/HTTP errors) |
| 15 | Historical Nilgiris perimeter calibration | **NOT TESTED** | Independent time-stamped Nilgiris historical fire perimeters not yet available locally |

---

## 2. Integrated Regression Suites

- `python backend/tests/test_step7_integration.py` — **PASS** (`13/13` checks)
- `python backend/tests/test_step8_qa_bench.py` — **PASS** (`6/6` QA groups)
- `python backend/tests/test_step9_acceptance.py` — **PASS** (`15/15` acceptance criteria)
