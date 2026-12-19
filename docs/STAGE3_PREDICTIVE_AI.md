# FIRELINE AI — Stage 3: Predictive AI & Wildfire Risk Intelligence

## 1. Architecture Separation

All Stage 3 predictive models live inside **`backend/predictive/`**, strictly separate from the physics simulation engine (`backend/core/fire_engine.py`) and firefighting agent modules (`backend/core/agents.py`).

```text
backend/predictive/
  ignition_model.py     # Module 1: ML ignition risk (HGB + RF + heuristic baseline)
  spread_forecaster.py  # Module 2: Separate forecast grid + ensemble uncertainty + hindcast
  vulnerability.py      # Module 3: Ranked vulnerable regions & demo asset polygons
  service.py            # Cached orchestrator & honest evaluation report generator
```

Every API response explicitly sets `is_prediction: true` and visually distinguishes predictions from actual simulated fire states.

## 2. Module 1 — Ignition Risk Prediction

- **Static features (fit with 4-fold spatial-block `GroupKFold` over `16×16` blocks):** `elevation`, `slope`, `vegetation_density`, `vegetation_type`, `fuel_load`, `moisture`, `dist_road_m`.
- **Dynamic weather modulators:** `temperature`, `humidity`, `wind_speed`, `wind_exposure` (applied transparently because historical ignition records do not carry timestamped weather observations).
- **Models evaluated on identical spatial folds:**
  - `HistGradientBoostingClassifier`
  - `RandomForestClassifier`
  - Transparent `heuristic_baseline` formula
- **Exclusion rule:** Non-flammable (`veg_type = 0`), burning (`fire_state = 1`), burned (`fire_state = 2`), and firebreak (`fire_state = 3`) cells are strictly excluded (`category = "excluded"`, score `0.0`).
- **Explainability:** `explain_cell()` returns the top physical drivers behind each cell's risk category.

## 3. Module 2 — Fire Spread Forecasting

- Uses cloned `FireSimulationEngine` instances with **persistence weather** (no future weather leakage) into a separate forecast grid.
- Configurable horizons: **`30 min (3 steps)`**, **`1 h (6 steps)`**, **`2 h (12 steps)`**, **`3 h (18 steps)`**.
- **Uncertainty:** Bernoulli ensemble spread across Monte Carlo rollouts:
  $$\text{uncertainty} = 2\sqrt{p(1 - p)} \in [0, 1], \qquad \text{confidence} = 1 - \text{uncertainty}$$
  Highest uncertainty (`1.0`) occurs where rollouts disagree (`p = 0.5`); highest confidence (`1.0`) occurs where rollouts agree (`p = 0` or `p = 1`).
- **Hindcast validation:** Compares a persistence-weather forecast against an independent evolving-weather run using **Brier score**, **Precision**, **Recall**, **F1-score**, **IoU (CSI)**, and **arrival-time MAE (steps / min)**.

## 4. Module 3 — Vulnerable Region Identification

Scores and ranks **demonstration assets** (`is_demo_asset: true`) across:
- **Settlements** (`importance = 1.0`)
- **Command Base & Helipad Depot** (`importance = 0.95`)
- **Protected Dense Forest Stands** (`veg_type = 4 & density ≥ 0.84`, `importance = 0.72`)
- **Mountain Road Segments** (`dist_road_m ≤ 60 m`, `importance = 0.58`)

Exposure score combines forecast exposure probability, distance to active fire, and asset importance, returning plain-English explanations for each region.

## 5. Limitations & Honest Data Notice

1. Historical ignition labels in `data/raw/history.csv` are **synthetic stand-in data**, not official historical wildfire records.
2. Live weather variables are not present in the historical ignition CSV, so they modulate relative risk heuristically rather than being fit from historical weather events.
3. Vulnerable assets are **demonstration regions** generated from the terrain/vegetation dataset until official settlement/infrastructure shapefiles are supplied.
4. No metrics are fabricated; all values in `outputs/stage3_predictive_eval.json` are computed live from spatial-block CV and hindcast simulation runs.
