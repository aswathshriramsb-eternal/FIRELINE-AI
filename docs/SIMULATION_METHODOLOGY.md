# FIRELINE AI — Simulation & AI Methodology

## 1. Cellular Automaton Fire Propagation (`backend/core/fire_engine.py`)
- **Grid & Timestep:** `64 × 64` (`4,096` cells), `100 m × 100 m` (`1 ha = 0.01 km²`) per cell, **`10-minute`** timestep (`T_MAX = 144` = `24 h`).
- **Cell States:** `0 = unburned`, `1 = burning`, `2 = burned / extinguished`, `3 = cleared firebreak`.
- **Ignition Probability (8-neighbour):**
  $$P(\text{ignite } c \leftarrow n) = \min\!\left(0.95,\; P_0 \cdot f_{\text{fuel}}(c) \cdot f_{\text{moisture}}(c, \text{RH}, T) \cdot f_{\text{wind}}(v, \theta, \text{exposure}) \cdot \frac{f_{\text{slope}}(n \to c)}{d}\right) \cdot f_{\text{wet}}(c)$$
  with $P_0 = 0.30$, $K_W = 0.13$, $K_S = 3.0$, $M_{\text{ext}} = 40.0\%$.
- **Assumptions & Limitations:** No ember spotting, no crown-fire transitions, max spread 1 cell (`100 m`) per 10-min step per direction, constants plausible rather than field-calibrated to Nilgiris burn trials.

## 2. Predictive AI (`backend/predictive/`)
- **Ignition Risk:**
  - In **Nilgiris** mode (where historical FIRMS labels are pending): uses a **transparent Heuristic Baseline** combining dryness, fuel load, slope, built-up proximity, temperature, humidity, and wind exposure.
  - In **Synthetic** mode (where `history.csv` exists): evaluates `RandomForestClassifier` (`ROC-AUC 0.642`), `HistGradientBoostingClassifier` (`0.625`), and `Heuristic` (`0.608`) using **4-fold `GroupKFold` over `16×16` spatial blocks** to prevent spatial leakage.
  - Burning, burned, firebreak, and non-flammable cells are strictly excluded from new ignition scores.
- **Spread Forecasting:** Runs cloned `FireSimulationEngine` Monte Carlo rollouts under persistence weather (zero future leakage) across `30 min`, `1 h`, `2 h`, `3 h` horizons, computing ensemble uncertainty $2\sqrt{p(1-p)}$.

## 3. Autonomous Multi-Agent Coordination (`backend/core/agents.py`)
- **Fleet:** `3` Fire Engines (`speed=3`, `cap=6`, `cd=2`, `radius=2`), `2` Hand Crews (`speed=2`, `cap=4`, `cd=3`, 9-cell perpendicular firebreak), `1` Helicopter (`speed=7`, `cap=4`, `cd=3`, aerial).
- **Movement:** Simplified straight-line grid movement avoiding active burning cells for ground units (not road-constrained).
- **Baseline:** Each unit independently targets the nearest burning cell.
- **Optimised:** Every `2` steps (or on wind shift `>25°` / `>30%` speed): Monte Carlo look-ahead scores expected loss $p \cdot (0.3 + \text{vuln}) \cdot (1 + 4 \cdot \text{asset})$; Hungarian assignment (`linear_sum_assignment`) pairs engines/helicopter to high-threat flame-front cells and crews to reachable ahead-of-fire break sites.
