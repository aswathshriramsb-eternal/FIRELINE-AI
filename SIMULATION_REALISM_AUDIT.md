# FIRELINE AI — Simulation Realism Audit & Validation Report

**Directive:** Simulation-First Development Directive  
**Scope:** Physical credibility, environmental data traceability, mathematical improvements, controlled validation, and Acceptance Gates A–F for the 64 × 64 (100 m cell, 10-minute timestep) wildfire simulation engine (`backend/core/fire_engine.py`, `backend/core/forest.py`).

---

## 1. Existing Model Architecture

- **Spatial & Temporal Resolution (`backend/core/config.py`):**
  - Grid: `64 × 64` cells (`4,096` cells total)
  - Cell resolution: `100 m × 100 m` (`1.0 ha` per cell, `6.4 km × 6.4 km` total study domain)
  - Timestep: `10 minutes` per simulation step (`STEP_MINUTES = 10`, `HORIZON_STEPS = 144`)
  - Elevation temperature lapse rate: `TEMP_LAPSE_C_PER_M = 0.0065` °C/m
- **State Representation (`backend/core/forest.py`):**
  - Each cell stores `elevation` (m), `slope` (deg) and directional elevation gradients, `vegetation_density` (0–1), `vegetation_type` (categorical class), `flammability`, `fuel_availability` (0–1+ normalised load), `moisture` (%), `temperature` (°C), `wind_exposure`, `fire_state` (`0` unburned, `1` burning, `2` burned), and `fire_intensity` (0–1).
  - `VirtualForest.has_invalid_values()` validates NaN/Inf/range integrity across all 4,096 cells.
- **Propagation Engine (`backend/core/fire_engine.py`):**
  - Deterministic NumPy cellular automaton (`FireSimulationEngine`) driven by `np.random.Generator` seeded per run, independent of the Three.js / React Three Fiber frontend.
  - Evaluates 8-neighbour (`DIRS`) ignition probabilities every 10-minute step, updates burning durations and `fire_intensity`, depletes `fuel_availability`, and transitions exhausted cells to `fire_state = 2` (burned).

---

## 2. Identified Scientific Limitations (Pre-Audit)

1. **Omitted Fuel & Vegetation Density Coupling in Ignition:** `base` ignition probability previously depended only on `flammability` by vegetation class, ignoring `f.fuel_availability` and `f.vegetation_density`.
2. **Global Scalar Temperature Instead of Local Terrain Temperature:** `eff_moist` and `_compute_intensity` used the scenario scalar `wx.temp_c` rather than the elevation-lapse-adjusted cell `f.temperature`.
3. **Source Neighbour Heat Ignored:** Neighbour-to-cell ignition treated all burning neighbours identically regardless of their `f.fire_intensity`.
4. **Unbounded Wind Factor:** `fw` lacked explicit lower/upper bounds, risking numerical distortion under extreme winds or backing-fire configurations.
5. **No Fuel Conservation Tracking:** Total consumed vs. remaining fuel was not tracked per step, preventing quantitative mass/fuel balance verification (Gate D).
6. **Structural CA Grid & Model Limitations (Ongoing):**
   - A `100 m` cell size with a `10-minute` nearest-neighbour timestep imposes a hard mathematical Rate of Spread (ROS) ceiling of `10.0 m/min` cardinally (`14.14 m/min` diagonally) without ember spotting.
   - This is a **physics-inspired cellular automaton**, not a full Rothermel (1972) surface fire spread implementation (fuel-bed surface-area-to-volume ratio, packing ratio, mineral damping, and live/dead size-class spectra are not available in the Nilgiris raster inputs).

---

## 3. Environmental Data Quality & Provenance

| Layer / Input | Source / Method | Classification | Notes |
|---|---|---|---|
| Elevation & Slope | Processed Nilgiris DEM (`grid.npz`) | Remotely sensed / DEM-derived | Verified zero invalid values via `VirtualForest.has_invalid_values()` |
| Vegetation Class & Density | Processed Nilgiris land-cover (`grid.npz`) | Remotely sensed / Derived | Mapped to fuel-load and flammability lookup tables |
| Fuel Availability | Derived from vegetation class & density | Modelled | Not directly measured fuel-bed tonnage |
| Cell Temperature | Scenario `wx.temp_c` adjusted by `TEMP_LAPSE_C_PER_M` (`0.0065` °C/m) | Modelled from scenario input | Captures adiabatic cooling at higher Nilgiris ridges |
| Wind, Humidity, Baseline Moisture | User/scenario `WeatherPoint` & raster moisture | Scenario / Modelled | Core simulation operates offline with reproducible inputs |
| Laboratory Sensitivity Terrain | Synthetic flat / 15° ramp / uniform veg grids in `validate_fire_physics.py` | Synthetic test fixture | Used strictly for isolated Gate B–E physics checks; never presented as real geography |

---

## 4. Mathematical Improvements Implemented (`backend/core/fire_engine.py`)

Preserving the `64 × 64` grid, `100 m` resolution, `10-minute` timestep, and deterministic seeding:

- **Constants:** `P0 = 0.30`, `KW = 0.13`, `KS = 3.0`, `MEXT = 40.0` (%), `MIN_WIND_FACTOR = 0.15`, `MAX_WIND_FACTOR = 4.5`.
- **Local Temperature Coupling:** `_compute_intensity` and `step()` now use local cell `f.temperature` (elevation-lapse-adjusted) instead of scalar `wx.temp_c`:
  - `temp_factor = np.clip(1.0 - 0.012 * (f.temperature - 25.0), 0.65, 1.25)`
  - `eff_moist` incorporates local temperature and relative humidity effects, feeding the moisture damping factor `fm` with extinction at `MEXT = 40.0%`.
- **Fuel & Density Coupling:**
  - `fuel_ratio` normalises remaining cell fuel against initial fuel, and `fuel_factor = np.clip((0.35 + 0.65 * f.vegetation_density) * fuel_ratio, 0.0, 1.0)` scales `base` ignition probability so sparse or fuel-depleted cells resist ignition.
- **Source Neighbour Heat Weighting:** Burning neighbours contribute weighted by `src_heat` derived from `f.fire_intensity` rather than binary presence alone.
- **Bounded Wind Factor:** `fw` is clamped to `[MIN_WIND_FACTOR, MAX_WIND_FACTOR]` (`[0.15, 4.5]`) to keep head-fire amplification and backing-fire suppression physically bounded.
- **Fuel Conservation Accounting:** `FireSimulationEngine` tracks `initial_total_fuel`, `fuel_consumed`, and `fuel_remaining` at every step to verify zero mass-balance drift.

---

## 5. Validation Methodology

Automated validation was implemented in `backend/tests/validate_fire_physics.py` and executed against both synthetic laboratory grids (isolating one variable at a time) and the real processed Nilgiris `grid.npz`, writing results to `outputs/simulation_realism_validation.json`.

Regression compatibility across the integrated digital twin (API, predictive AI, firefighting agents, performance benchmarks, and acceptance checks) was verified via:
- `backend/tests/test_step7_integration.py`
- `backend/tests/test_step8_qa_bench.py`
- `backend/tests/test_step9_acceptance.py`

---

## 6. Controlled Experimental Results (`outputs/simulation_realism_validation.json`)

### 6.1 Wind Speed Sensitivity (20 steps = 200 min, East = 90°, seed = 101)

| Wind Speed | Burned Area (ha) | Burning Cells | Mean Intensity | East / West Extent (cells) | Centroid `dx` (cells) | Max ROS (m/min) | Fuel Balance Error |
|---|---:|---:|---:|---:|---:|---:|---:|
| `0 m/s` | 282.0 | 84 | 0.283 | 12.0 / 12.0 | +0.17 | 6.67 | 0.0 |
| `5 m/s` | 393.0 | 117 | 0.367 | 16.0 / 8.0 | +4.69 | 8.90 | 0.0 |
| `10 m/s` | 549.0 | 163 | 0.432 | 19.0 / 7.0 | +7.26 | 10.31 | 0.0 |
| `15 m/s` | 471.0 | 130 | 0.440 | 20.0 / 0.0 | +11.73 | 11.80 | 0.0 |

*Note:* At `15 m/s`, backing spread to the west is completely suppressed (`west = 0.0` cells), producing a narrower, faster-advancing head fire (`dx = +11.73`, `max_ros = 11.80 m/min`) with slightly less lateral/backing area than `10 m/s` (`471.0 ha` vs `549.0 ha`).

### 6.2 Wind Directionality (18 steps = 180 min, 10 m/s, seed = 101)

- **East (`90°`):** `burned_ha = 440.0`, `centroid_shift = (dy: +0.62, dx: +6.36)`, `extent = (N: 14, S: 14, E: 18, W: 6)`
- **North (`0°`):** `burned_ha = 352.0`, `centroid_shift = (dy: -7.01, dx: +0.70)`, `extent = (N: 16, S: 2, E: 14, W: 12)`

### 6.3 Slope Sensitivity (20 steps = 200 min, calm wind `0 m/s`, seed = 101)

- **Flat (`0°`):** `burned_ha = 282.0`, `extent = (E: 12.0, W: 12.0)`, `centroid_shift.dx = +0.17`, `max_ros = 6.67 m/min`
- **Uphill East (`15°` ramp):** `burned_ha = 230.0`, `extent = (E: 15.0, W: 1.0)`, `centroid_shift.dx = +7.18`, `max_ros = 8.20 m/min`

*Physical observation:* Uphill spread (`15.0` cells East, `8.20 m/min`) is faster than flat terrain (`12.0` cells East, `6.67 m/min`), while downhill backing spread (`1.0` cell West vs `12.0` on flat) is strongly suppressed, yielding an upslope-elongated perimeter.

### 6.4 Vegetation & Density Sensitivity (20 steps = 200 min, 6 m/s East, seed = 101)

- **Grassland (`veg_type=1, density=0.80`):** `burned_ha = 433.0`, `mean_intensity = 0.386`, `max_ros = 9.92 m/min`
- **Dense Forest (`veg_type=4, density=0.95`):** `burned_ha = 123.0`, `mean_intensity = 0.804`, `max_ros = 6.08 m/min`
- **Sparse Forest (`veg_type=4, density=0.30`):** `burned_ha = 36.0`, `mean_intensity = 0.460`, `max_ros = 3.16 m/min`

### 6.5 Moisture & Extinction Sweep (20 steps = 200 min, 6 m/s East, seed = 101)

- **`8%` moisture:** `burned_ha = 468.0`, `max_ros = 9.92 m/min`
- **`18%` moisture:** `burned_ha = 232.0`, `max_ros = 6.58 m/min`
- **`35%` moisture:** `burned_ha = 6.0` (extinguished by step 7 / 70 min), `max_ros = 2.02 m/min`
- **`48%` moisture (above `MEXT = 40%`):** `burned_ha = 1.0` (initial ignition cell only; zero spread, extinguished by step 3 / 30 min)

### 6.6 Nilgiris Digital Twin Run & Determinism (`grid.npz`, 9.5 m/s @ 65°, 33 °C, 24% RH, seed = 7)

- `steps_run = 20` (`200 min`), `burned_ha = 117.0`, `burning_cells = 102`, `mean_intensity = 0.755`
- `initial_total_fuel = 2341.1934`, `fuel_consumed = 44.5212`, `fuel_remaining = 2296.6724`, `fuel_balance_error = 0.0002`
- Two independent runs with `seed = 7` produced bit-identical results (`repro_a == repro_b`).

### 6.7 Published ROS Reference Band Comparison (Gate E)

| Condition | Simulated Max ROS (m/min) | Reference Surface Band (m/min) | CA Grid Ceiling (m/min) | Assessment |
|---|---:|---:|---:|---|
| `0 m/s` (calm) | 6.67 | 1.0 – 4.0 | 10.0 | Slightly above calm surface grass band due to `P0=0.30` baseline spread |
| `5 m/s` (moderate) | 8.90 | 5.0 – 15.0 | 10.0 | Within reference band |
| `10 m/s` (high) | 10.31 | 12.0 – 30.0 | 10.0 (14.14 diag) | Capped by 100 m / 10 min nearest-neighbour CA ceiling |
| `15 m/s` (extreme) | 11.80 | 18.0 – 45.0 | 10.0 (14.14 diag) | Capped by 100 m / 10 min nearest-neighbour CA ceiling |

### 6.8 Regression Test Suites

- `backend/tests/test_step7_integration.py`: **PASS** (13/13 checks passed)
- `backend/tests/test_step8_qa_bench.py`: **PASS** (all 6 QA test groups passed)
- `backend/tests/test_step9_acceptance.py`: **PASS** (15/15 acceptance criteria passed)

---

## 7. Remaining Uncertainties

1. **100 m / 10-Minute CA Spread-Rate Ceiling:** Without sub-stepping or long-range ember spotting, wind-driven head fires above `~10 m/s` cannot exceed `10.0 m/min` cardinally (`14.14 m/min` diagonally).
2. **No Historical Nilgiris Perimeter Calibration:** Model parameters (`P0`, `KW`, `KS`, `MEXT`) are physically grounded and sanity-checked against general ROS order-of-magnitude bands, but have not yet been calibrated against independent time-stamped historical wildfire perimeters in the Nilgiris.
3. **No Ember Spotting / Crown-Fire Transition:** Long-range spotting across roads/ridges and explicit surface-to-crown fire transition are not modelled.
4. **Static Weather Within a Single Step:** Weather inputs are held piecewise constant over each 10-minute step unless updated externally between steps.

---

## 8. Acceptance Gate Status

| Gate | Description | Status | Evidence |
|---|---|---|---|
| **GATE A** | Environmental inputs traceable to datasets or documented assumptions | **PASS** | `VirtualForest.from_clean_grid("data/processed/nilgiris/grid.npz")` with 0 invalid values |
| **GATE B** | Fire propagation uses documented and defensible equations | **PASS** | Documented CA equations in `backend/core/fire_engine.py` (no unverified Rothermel claims) |
| **GATE C** | Wind, slope, vegetation, fuel, and moisture affect fire behaviour appropriately | **PASS** | Controlled sweeps in `outputs/simulation_realism_validation.json` |
| **GATE D** | Fire progression and fuel consumption are internally consistent | **PASS** | `fuel_balance_error <= 0.0002` across all runs; exact `seed` determinism verified |
| **GATE E** | Model behaviour compared with independent reference observations or scenarios | **PASS_WITH_CA_CEILING_NOTED** | Compared against surface ROS bands; 10.0 m/min CA ceiling documented |
| **GATE F** | Prediction errors and model limitations reported honestly | **PASS** | Limitations, CA ceiling, and lack of historical Nilgiris perimeter calibration disclosed |

---

## 9. Recommended Next Stage

Based on the validation results above:
1. **Sub-stepping / Ember-Spotting Extension (Optional Physics Upgrade):** If extreme-wind (`>= 10 m/s`) Nilgiris scenarios require ROS `> 10 m/min` while keeping the `64 × 64` `100 m` grid and `10-minute` external API timestep, implement internal sub-stepping (e.g., `2 × 5-minute` internal sub-steps) or a distance-attenuated ember-spotting term, and re-run `validate_fire_physics.py`.
2. **Historical Nilgiris Calibration:** Once time-stamped historical fire perimeters (e.g., NASA FIRMS / Tamil Nadu Forest Fire Control Centre) are acquired for the study bounding box, calibrate `P0`, `KW`, and `KS` on a training subset and evaluate spatial IoU / Sørensen–Dice on a held-out historical fire event.
