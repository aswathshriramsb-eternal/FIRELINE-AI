# FIRELINE AI — Simulation Model Documentation

*(See also [SIMULATION_MODEL_METHODOLOGY.md](file:///d:/OneDrive/Documents/fireline/SIMULATION_MODEL_METHODOLOGY.md) and [SIMULATION_REALISM_AUDIT.md](file:///d:/OneDrive/Documents/fireline/SIMULATION_REALISM_AUDIT.md) for complete derivations and audit evidence.)*

## 1. Core Simulation Parameters
- **Grid:** `64 × 64` (`4,096` cells), `100 m × 100 m` (`1.0 ha` / `0.01 km²` per cell)
- **Timestep:** `10 minutes` (`STEP_MINUTES = 10`)
- **Fire States:** `STATE_UNBURNED = 0`, `STATE_BURNING = 1`, `STATE_BURNED = 2`, `STATE_FIREBREAK = 3`
- **Boundary Conditions:** Absorbing non-wrapping Dirichlet boundaries (`_shift` fills outside cells with `0` / `False`).
- **Model Classification:** Physics-inspired stochastic cellular automaton (explicitly **not** Rothermel 1972).

## 2. Key Physical Equations
- **Elevation Lapse Temperature:** $T_{\text{cell}} = T_{\text{ambient}} - 0.0065 \cdot (E_{\text{cell}} - \bar{E})$
- **Effective Moisture & Extinction ($M_{\text{ext}} = 40\%$):**
  $$\text{eff\_moist} = M_{\text{cell}} \cdot (0.7 + 0.6 \cdot \text{RH}/60.0) \cdot \text{clip}(1.0 - 0.012(T_{\text{cell}} - 25.0), 0.65, 1.25)$$
  $$f_m = \text{clip}(1.0 - \text{eff\_moist} / 40.0,\; 0.0,\; 1.0)$$
- **Fuel & Density Coupling:** $\text{fuel\_factor} = \text{clip}((0.35 + 0.65 \cdot \text{veg\_density}) \cdot (\text{fuel\_avail} / \text{base\_fuel}),\; 0.0,\; 1.0)$
- **Directional Wind & Slope:** $f_w = \text{clip}(\exp(0.13 \cdot U_{\text{local}} \cdot \cos\theta),\; 0.15,\; 4.5)$, $f_s = \exp(3.0 \cdot \tan\phi) / d$
- **Synchronous Neighbour Spread:** $p_{\text{ign}} = \min(\text{base} \cdot f_w \cdot \text{src\_heat} \cdot f_s,\; 0.95)$
