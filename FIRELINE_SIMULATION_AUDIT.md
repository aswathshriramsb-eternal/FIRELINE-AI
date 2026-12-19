# FIRELINE AI — Wildfire Simulation Audit

*(Consolidates [SIMULATION_REALISM_AUDIT.md](file:///d:/OneDrive/Documents/fireline/SIMULATION_REALISM_AUDIT.md) and [SIMULATION_VALIDATION_REPORT.md](file:///d:/OneDrive/Documents/fireline/SIMULATION_VALIDATION_REPORT.md).)*

- **Grid & Timestep:** Verified `64 × 64` (`4,096` cells), `100 m × 100 m` (`6.4 km × 6.4 km`), `10-minute` timestep, absorbing non-wrapping Dirichlet boundaries, and deterministic seeding (`repro_a == repro_b` for `seed=7`).
- **Physical Drivers Verified (`validate_fire_physics.py`):**
  - Wind speed (`0/5/10/15 m/s`) & direction (`90° E` vs `0° N`)
  - Slope (`15°` uphill vs flat)
  - Vegetation density (`0.95` vs `0.30` forest)
  - Moisture damping & extinction (`MEXT = 40%`: `0` spread at `48%`)
  - Fuel conservation (`fuel_balance_error <= 0.0002`)
  - Irreversibility (`STATE_BURNED` never reverts)
- **Live UI Sync:** Verified UI metrics match `/api/state` at Steps 4, 5, 15, and Heatwave Step 3.
- **Limitations:** `100 m / 10 min` nearest-neighbour CA imposes a `10.0 m/min` cardinal (`14.14 m/min` diagonal) ROS ceiling; not a Rothermel (1972) model; not calibrated against historical Nilgiris fire perimeters.
