# FIRELINE AI — Simulation Validation Report

**Validation Script:** `backend/tests/validate_fire_physics.py`  
**Output Artifact:** `outputs/simulation_realism_validation.json`

---

## 1. Validation Approach

Validation is split into:
1. **Environmental Input & Traceability Checks (Gate A):** Verify `data/processed/nilgiris/grid.npz` (`64 × 64` cells) has zero NaN/Inf/out-of-range values across all 9 cell attributes.
2. **Controlled Laboratory Sensitivity Experiments (Gates B & C):** Isolate one environmental variable at a time on synthetic laboratory grids (wind speed, wind direction, `15°` slope vs flat terrain, vegetation type/density, moisture & `MEXT=40%` extinction) with fixed seeds (`seed=101`).
3. **Conservation, Boundary & Reproducibility Checks (Gate D):** Verify `fuel_balance_error < 0.05`, non-wrapping absorbing grid boundaries, `STATE_BURNED` irreversibility, and bit-identical reproducibility (`seed=7` on Nilgiris `grid.npz`).
4. **Independent Reference Comparison (Gate E):** Compare simulated max Rate of Spread (ROS) against published surface-fire ROS order-of-magnitude bands, explicitly documenting the `100 m / 10 min` CA ceiling (`10.0 m/min` cardinal, `14.14 m/min` diagonal).
5. **Legacy vs. Improved Model Comparison:** Run identical initial conditions on the pre-audit CA equations vs. the improved `FireSimulationEngine`.

---

## 2. Controlled Experimental Results

- **Wind Speed (`0 / 5 / 10 / 15 m/s` East, 20 steps):** `282.0 / 393.0 / 549.0 / 471.0 ha`; max ROS `6.67 / 8.90 / 10.31 / 11.80 m/min`; Eastward centroid shift `+0.17 / +4.69 / +7.26 / +11.73` cells.
- **Wind Direction (`90° E` vs `0° N`, 18 steps, `10 m/s`):** East centroid `(dy: +0.62, dx: +6.36)`; North centroid `(dy: -7.01, dx: +0.70)`.
- **Slope (`0°` flat vs `15°` East ramp, calm `0 m/s`, 20 steps):** Uphill East extent `15.0` vs `12.0` cells (`8.20` vs `6.67 m/min` max ROS); downhill West extent suppressed to `1.0` cell (`230.0 ha` vs `282.0 ha`).
- **Vegetation & Density (`6 m/s` East, 20 steps):** Grassland (`0.80`) `433.0 ha`; Dense Forest (`0.95`) `123.0 ha` (`mean_intensity=0.804`); Sparse Forest (`0.30`) `36.0 ha` (`mean_intensity=0.460`).
- **Moisture & Extinction (`8% / 18% / 35% / 48%`):** `468.0 / 232.0 / 6.0 / 1.0 ha` (zero spread above `MEXT=40%`).
- **Nilgiris Dry Afternoon (`grid.npz`, `9.5 m/s @ 65°`, `33 °C`, `24% RH`, `-6%` moisture offset, `seed=7`):** `117.0 ha`, `fuel_consumed=44.5212`, `fuel_remaining=2296.6724`, `fuel_balance_error=0.0002`, bit-identical across runs.

---

## 3. Legacy vs. Improved Model Comparison

| Scenario (Identical Seed & Inputs) | Legacy Burned Area (ha) | Improved Burned Area (ha) | Explanation of Change |
|---|---:|---:|---|
| Nilgiris `grid.npz` (`seed=7`, 20 steps) | 116.0 | 117.0 | Dense Nilgiris forest has high density/fuel; local temperature lapse & `src_heat` slightly adjust perimeter cells. |
| Sparse Forest (`veg_type=4, density=0.30`, `seed=101`) | 117.0 | 36.0 | Legacy model omitted `vegetation_density` & `fuel_availability` from ignition probability; improved model scales `base` by `fuel_factor`. |

---

## 4. Acceptance Gate Summary

| Gate | Status | Notes |
|---|---|---|
| GATE A — Environmental Traceability | **PASS** | `grid.npz` verified with 0 invalid cells |
| GATE B — Defensible Equations | **PASS** | Documented CA equations; no unverified Rothermel claims |
| GATE C — Directional & Env Sensitivity | **PASS** | Wind, slope, vegetation, fuel, moisture all verified |
| GATE D — Fuel Conservation & Determinism | **PASS** | `fuel_balance_error <= 0.0002`; exact `seed` determinism |
| GATE E — Reference ROS Comparison | **PASS_WITH_CA_CEILING_NOTED** | `10.0 m/min` CA ceiling at `>= 10 m/s` documented |
| GATE F — Limitations Disclosed | **PASS** | CA ceiling & lack of historical Nilgiris perimeter calibration disclosed |
