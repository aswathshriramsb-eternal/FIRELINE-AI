# FIRELINE AI — Simulation Model Methodology

**Scope:** Mathematical formulation, temporal/spatial consistency rules, environmental coupling, and quantitative metrics of the `64 × 64` (`100 m`, `10-minute`) wildfire simulation engine (`backend/core/fire_engine.py`, `backend/core/forest.py`).

---

## 1. Domain & Discretisation

- **Grid:** `64 × 64` cells (`4,096` total cells), `CELL_SIZE_M = 100` m (`1.0 ha` = `0.01 km²` per cell, `6.4 km × 6.4 km` total domain).
- **Timestep:** `STEP_MINUTES = 10` min per discrete step (`HORIZON_STEPS = 144` = 24 hours).
- **Boundary Conditions:** Non-wrapping absorbing Dirichlet boundaries (`_shift(..., fill=0 | False)`). Fire cannot wrap across opposite edges of the `64 × 64` domain.
- **Model Family:** Physics-inspired stochastic cellular automaton (CA). **Note:** This is *not* a Rothermel (1972) surface fire spread model; Rothermel inputs (fuel-bed surface-area-to-volume ratio, packing ratio, mineral damping, multi-size-class dead/live moisture spectra) are not available in the Nilgiris raster dataset.

---

## 2. Environmental Coupling (`VirtualForest.apply_environment`)

- **Local Cell Temperature:** Scenario ambient temperature `wx.temp_c` adjusted by elevation relative to the domain mean elevation using `TEMP_LAPSE_C_PER_M = 0.0065` °C/m.
- **Terrain Slope & Aspect:** Derived via `np.gradient(elevation, 100.0)` and precomputed directional tangent `tan_phi = clip(dz / (dist * 100.0), -0.7, 0.7)` for each of the 8 neighbours (`DIRS`).
- **Wind Exposure:** Terrain topographic position (`tpi`) and aspect alignment modulate `f.wind_exposure`.

---

## 3. Fire Propagation Equations (`FireSimulationEngine.step`)

### 3.1 Effective Fuel Moisture & Damping
$$\text{temp\_factor} = \text{clip}\big(1.0 - 0.012 \cdot (T_{\text{cell}} - 25.0),\; 0.65,\; 1.25\big)$$
$$\text{eff\_moist} = M_{\text{cell}} \cdot \left(0.7 + 0.6 \cdot \frac{\text{RH}}{60.0}\right) \cdot \text{temp\_factor}$$
$$f_m = \text{clip}\left(1.0 - \frac{\text{eff\_moist}}{M_{\text{ext}}},\; 0.0,\; 1.0\right), \quad M_{\text{ext}} = 40.0\%$$

### 3.2 Fuel & Vegetation Density Factor
$$\text{fuel\_ratio} = \frac{\text{fuel\_availability}}{\max(\text{base\_fuel}, 10^{-5})}$$
$$\text{fuel\_factor} = \text{clip}\big((0.35 + 0.65 \cdot \text{veg\_density}) \cdot \text{fuel\_ratio},\; 0.0,\; 1.0\big)$$
$$\text{base} = P_0 \cdot \text{flammability} \cdot \text{fuel\_factor} \cdot f_m \cdot \text{wet\_factor} \cdot \mathbb{1}_{\text{unburned}}, \quad P_0 = 0.30$$

### 3.3 Directional Wind, Slope & Source Heat Propagation
For each of the 8 neighbours $(dy, dx) \in \text{DIRS}$ at Euclidean cell distance $d = \sqrt{dy^2 + dx^2}$:
$$\cos\theta = \frac{dx \sin\psi - dy \cos\psi}{d}$$
$$f_w = \text{clip}\big(\exp(K_w \cdot U_{\text{local}} \cdot \cos\theta),\; 0.15,\; 4.5\big), \quad K_w = 0.13$$
$$f_s = \frac{\exp(K_s \cdot \tan\phi)}{d}, \quad K_s = 3.0$$
$$\text{src\_heat} = \text{clip}\big(0.70 + 0.50 \cdot I_{\text{src}},\; 0.55,\; 1.20\big)$$
$$p_{\text{ign}} = \min\big(\text{base} \cdot f_w \cdot \text{src\_heat} \cdot f_s,\; 0.95\big)$$

Independent neighbour survival probability is accumulated across all burning neighbours:
$$P_{\text{keep}} = \prod_{i \in \text{burning nbrs}} (1 - p_{\text{ign}, i}), \quad \text{newly\_ignited} \iff u \sim \mathcal{U}(0,1) > P_{\text{keep}}$$

---

## 4. State Transitions, Fuel Consumption & Intensity

1. **Synchronous Update:** `burning` is snapshotted before computing `newly_ignited`, preventing same-step multi-hop chaining.
2. **Fuel Consumption:** Each burning cell consumes `step_burn = min(fuel_availability, base_fuel / burn_duration)` per step; upon timer expiry (`timer <= 0`), remaining cell fuel is added to `fuel_consumed`, `fuel_availability` is zeroed, and the cell transitions to `STATE_BURNED` (`2`).
3. **Irreversibility:** `STATE_BURNED` cells never revert to `STATE_UNBURNED` or `STATE_BURNING`.
4. **Fire Intensity (`_compute_intensity`):** Normalised `[0.18, 1.0]` for burning cells as a function of burn-duration progress curve, dryness (`1 - eff_m / MEXT`), local wind boost, and `base_fuel`.

---

## 5. Quantitative Metrics (`FireSimulationEngine.step` output)

Computed directly from the simulation grid state at every 10-minute step:
- `burned_ha`, `burned_km2`: `(burning_cells + burned_cells) × 1.0 ha` (`0.01 km²`)
- `burning_cells`, `burned_cells`, `new_ignitions`, `firebreak_cells`
- `fire_perimeter_cells`, `fire_perimeter_m` (4-connected boundary edge length × `100 m`)
- `max_spread_distance_m` (max Euclidean distance from ignition centroid to affected cells)
- `spread_direction_deg` (bearing from ignition centroid to affected centroid, `0=N, 90=E`)
- `estimated_ros_m_per_min` (`max_spread_distance_m / elapsed_min`)
- `time_min` (`step_count × 10`), `fuel_consumed`, `fuel_remaining`, `mean_intensity`, `max_intensity`
