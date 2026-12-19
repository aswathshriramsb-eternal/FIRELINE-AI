# FIRELINE AI — Fire Simulation Methodology (`FIRE_SIMULATION_METHODOLOGY.md`)

1. **Grid & Temporal Resolution:** Exact `64 × 64` cell grid (`4,096` cells), `100 m × 100 m` cell size (`6.4 km × 6.4 km` study region), `10-minute` discrete timesteps, `24 h` (`144` steps) default horizon.
2. **Cell State Variables:** Elevation (`m`), slope (`deg`), vegetation type & density, fuel availability `[0..1]`, moisture (`%`), wind exposure factor, temperature (`°C`), fire state (`STATE_UNBURNED`, `STATE_BURNING`, `STATE_BURNED`, `STATE_FIREBREAK`), fire intensity, and burn age.
3. **Propagation Mechanics (`FireSimulationEngine`):**
   - Combines cardinal & diagonal neighbour heat transfer weighted by wind vector alignment (`wind_speed_ms`, `wind_to_deg`), terrain slope uphill/downhill asymmetry, fuel availability factor, vegetation density, moisture damping with `MEXT = 40%` moisture of extinction, and deterministic `np.random.Generator(seed)`.
   - Absorbing grid boundaries (zero wrap-around) and irreversible `STATE_BURNED` transitions with tracked fuel consumption (`fuel_balance_error <= 0.0002`).
4. **Known Temporal/Spatial Ceiling:** Discrete `100 m / 10 min` cellular updates enforce a `10.0 m/min` cardinal (`14.14 m/min` diagonal) ROS ceiling. Equations do not claim full Rothermel equilibrium continuity.
