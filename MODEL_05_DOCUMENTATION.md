# MODEL 05 — Firefighting Resource Optimisation AI Documentation

**Module:** `backend/predictive/model_05_optimisation.py`  
**Core Agents & Comparison:** `backend/core/agents.py`, `backend/core/compare.py`  
**Evaluation Artifact:** `outputs/models/model_05_evaluation.json`  
**API Endpoints:** `GET /api/model05/recommend`, `GET /api/model05/evaluation`

> **Disclaimer:** Simulation-based decision-support prototype; **not** for real-world operational dispatch.

---

## 1. Resource Schema & Optimisation Inputs
Each simulated unit (`ResourceState`) tracks: `unit_id`, `name`, `kind` (`engine`, `crew`, `heli`), `(row, col)`, `available`, `operational_status`, `speed_cells_per_step`, `capacity`, `charges_remaining`, `cooldown_remaining`, `ground_only`, and `current_target`.

Optimisation uses:
- Active burning cell locations & `fire_intensity` (`FireSimulationEngine`)
- Predicted spread & asset exposure (`FireImpactAssessor` / Model 04)
- Euclidean travel cost & unit speed/capability constraints

---

## 2. Allocation Strategies & Dynamic Reassessment
1. **Baseline (`plan_baseline`):** Nearest-available-resource greedy assignment.
2. **Optimised (`plan_optimised`):** Risk-aware Hungarian assignment (`scipy.optimize.linear_sum_assignment`).
3. **MILP Multi-Objective Recommender (`ResourceOptimiserAI.recommend_milp`):** 0–1 Mixed-Integer Linear Program (`scipy.optimize.milp`) maximising `1.0 + 1.5 * (0.55 * intensity + 0.45 * asset_exposure) - 0.12 * travel_steps` subject to `<= 1` target per unit and `<= 1` unit per target.
4. **Dynamic Reassessment:** Flags `reassessment_needed = True` when an assigned unit becomes unavailable (`charges == 0` / `cooldown > 0`) or its target cell is no longer burning.

---

## 3. Deterministic Scenario Benchmark (`outputs/models/model_05_evaluation.json`)

Paired runs across `seeds = [7, 11, 19]` (`max_steps = 60`) on the Nilgiris `grid.npz`:

| Scenario | Strategy | Mean Burned (ha) | Mean Contain Steps | Mean Charges | Mean Travel (km) | Utilization (%) |
|---|---|---:|---:|---:|---:|---:|
| **nominal** | Baseline | 3.00 | **10.3** | 1.3 | **17.83** | 4.4 |
| **nominal** | Optimised | 3.00 | 11.0 | 1.3 | 19.18 | 4.4 |
| **wind_shift** *(shift at step 25)* | Baseline | 3.00 | **10.3** | 1.3 | **17.83** | 4.4 |
| **wind_shift** *(shift at step 25)* | Optimised | 3.00 | 11.0 | 1.3 | 19.18 | 4.4 |
| **heatwave** | Baseline | 7.67 | 11.3 | 1.7 | 20.53 | 5.6 |
| **heatwave** | **Optimised** | **7.33** | **10.7** | 1.7 | **19.06** | 5.6 |

*Honest observation:* Under mild conditions (`nominal`), both strategies contain fires rapidly (`3.0 ha`) and nearest-available baseline travels slightly less (`17.83` vs `19.18 km`). Under severe `heatwave` stress, risk-aware allocation reduces burned area (`7.33` vs `7.67 ha`), containment steps (`10.7` vs `11.3`), and travel (`19.06` vs `20.53 km`).

---

## 4. Verification
- `python -m pytest backend/tests/test_model_05_optimisation.py -v`: **PASS** (`2 passed in 10.35s`).
