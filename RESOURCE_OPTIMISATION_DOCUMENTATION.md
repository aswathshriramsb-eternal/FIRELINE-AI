# FIRELINE AI — Resource Optimisation Documentation (`RESOURCE_OPTIMISATION_DOCUMENTATION.md`)

1. **Fleet Specification (`6` Virtual Firefighting Units):**
   - `3` Fire Engines (ground water/suppression units), `2` Hand Crews (firebreak construction), `1` Helicopter (high-mobility aerial drops) with explicit positions, capacities/charges, speed, cooldowns, and assignment status (`backend/core/agents.py`).
2. **Strategies Compared:**
   - **Baseline (`baseline`):** Dispatches each available unit to its nearest active burning cell.
   - **Assign-Only Ablation (`assign_only`):** Risk-aware Hungarian/MILP dispatch without crew firebreak construction.
   - **Optimised (`optimised`):** `scipy.optimize.milp` / Hungarian risk-aware allocation incorporating predicted fire intensity (`Model 02`/`03`) and asset exposure (`Model 04`), paired with proactive crew firebreaks (`backend/predictive/model_05_optimisation.py`).
3. **Measured Paired Improvement (`outputs/results.md`, 20 seeds):**
   - *Nominal:* Burned area `-69.8%` (`1021.75` → `308.3 ha`, `p = 0.0005`), containment `-51.4%`, travel `-51.0%`, charges `-52.6%`, asset cells burned `-71.7%`.
   - *Stress:* Burned area `-76.0%` (`1742.65` → `418.8 ha`, `p = 0.0`), containment `-59.1%`.
4. **Operational Assumption:** Travel distances (`km`) are Euclidean (`straight-line`) estimates across the `100 m` grid rather than OSM road-constrained vehicle routing.
