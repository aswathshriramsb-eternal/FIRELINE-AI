# MODEL 02 — Wildfire Spread Forecasting AI Documentation

**Module:** `backend/predictive/model_02_spread.py`  
**Training CLI:** `backend/predictive/train_model_02.py`  
**Saved Artifacts:** `outputs/models/model_02_spread.joblib`, `outputs/models/model_02_evaluation.json`, `outputs/models/model_02_forecast_sample.json`  
**API Endpoints:** `GET /api/model02/forecast?horizon_min=30&rollouts=6`, `GET /api/model02/evaluation`

---

## 1. Objective & Constraints
- Forecasts spatial wildfire progression across the **64 × 64** (`100 m × 100 m`) grid at configurable **10-minute** intervals (`10, 20, 30, 60 min`, up to `240 min`).
- Operates **100% offline**, keeps predicted states strictly separated from observed and simulated fire states (`is_forecast = True`), and reuses `FireSimulationEngine` via `SpreadForecaster`.

---

## 2. Models Implemented & Architecture Choice
1. **Persistence Baseline (`persistence`):** Assumes no further spread beyond currently burning/burned cells.
2. **Physics-Based Simulation Ensemble (`physics_ensemble`):** Cloned `FireSimulationEngine` Monte Carlo rollouts (`SpreadForecaster`) with persistence weather.
3. **Hybrid Physics-Assisted ML (`hybrid_physics_ml`):** `HistGradientBoostingClassifier` trained on disjoint trajectories using 13 features: `physics_prob`, `arrival_norm`, 3×3 and 5×5 spatial burning-neighbour convolutions (`nbr_burn_3x3`, `nbr_burn_5x5`), `slope`, `veg_density`, `fuel_avail`, `moisture`, `wind_speed_ms`, `wind_align_cos`, `temp_c`, `humidity_pct`, and `horizon_steps`.

*Why CNN / ConvLSTM was omitted:* PyTorch and TensorFlow are not installed on this host, and multi-event time-stamped historical Nilgiris fire-perimeter sequences are unavailable.

---

## 3. Non-Leaking Evaluation Results (`outputs/models/model_02_evaluation.json`)

Evaluated on **disjoint held-out `wind_shift` trajectories** (`ignitions = (18,22), (34,30)`, `seeds = 501, 502`, zero temporal overlap with training trajectories):

| Horizon | Model | IoU | Precision | Recall | F1 | Area Error (ha) | Perimeter Dist (m) | Arrival MAE (min) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| **10 min** | Persistence | **0.8132** | 1.0000 | 0.8132 | **0.8963** | 2.0 | **13.4** | — |
| **10 min** | Physics Ensemble | 0.7678 | 0.8869 | 0.8517 | 0.8685 | **0.5** | 16.4 | 5.8 |
| **10 min** | Hybrid Physics-ML | 0.7250 | 0.7500 | **0.9616** | 0.8403 | 2.5 | 15.2 | 5.8 |
| **20 min** | Persistence | 0.6111 | 1.0000 | 0.6111 | 0.7571 | 5.5 | 32.4 | — |
| **20 min** | **Physics Ensemble** | **0.7044** | 0.8129 | **0.8334** | **0.8229** | **0.5** | **23.6** | 6.2 |
| **20 min** | Hybrid Physics-ML | 0.6120 | 0.7017 | **0.8334** | 0.7593 | 2.0 | 29.4 | 6.2 |
| **30 min** | Persistence | 0.4674 | 1.0000 | 0.4674 | 0.6364 | 9.5 | 57.2 | — |
| **30 min** | **Physics Ensemble** | **0.6949** | 0.8296 | 0.8079 | **0.8178** | **1.0** | **30.2** | 8.0 |
| **30 min** | Hybrid Physics-ML | 0.5411 | 0.5477 | **0.9783** | 0.7022 | 13.5 | 72.4 | 8.0 |
| **60 min** | Persistence | 0.3038 | 1.0000 | 0.3038 | 0.4615 | 21.5 | 110.4 | — |
| **60 min** | **Physics Ensemble** | **0.6595** | 0.7777 | 0.8133 | **0.7941** | **1.5** | **46.5** | 12.1 |
| **60 min** | Hybrid Physics-ML | 0.5955 | 0.6386 | **0.9106** | 0.7419 | 10.0 | 68.0 | 12.1 |

**Key takeaway:** For `20–60 min` horizons, the **Physics Ensemble** outperforms both Persistence and the `0.35`-threshold Hybrid ML wrapper on IoU, F1, burned-area error, and perimeter distance, while Hybrid ML provides higher recall (`0.91–0.98`) for conservative evacuation/containment envelopes.

---

## 4. Limitations
- Evaluated against independent `wind_shift` simulation rollouts rather than observed historical Nilgiris fire perimeters; **no real-world spread accuracy is claimed**.
- Persistence weather assumption inside `SpreadForecaster` means sudden unforecast wind shifts introduce arrival-time and perimeter error over longer horizons.
