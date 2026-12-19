# MODEL 01 — Fire Ignition Risk Prediction AI Documentation

**Module:** `backend/predictive/model_01_ignition.py`  
**Training CLI:** `backend/predictive/train_model_01.py`  
**Saved Artifacts:** `outputs/models/model_01_ignition.joblib`, `outputs/models/model_01_evaluation.json`, `outputs/models/model_01_risk_map.json`  
**API Endpoints:** `GET /api/model01/predict`, `GET /api/model01/evaluation`

---

## 1. Objective & Grid Constraints
- Predicts relative wildfire ignition likelihood (`[0.0, 1.0]`) across the **64 × 64** (`100 m × 100 m`, `4,096` cells) study grid.
- Supports **100% offline inference** from the saved `joblib` artifact without modifying or replacing the core cellular-automaton fire simulation engine.
- Excludes non-flammable (`veg_type == 0`) and already burning/burned/firebreak cells from new ignition risk predictions.

---

## 2. Input Features, Sources & Limitations

| Feature | Source | Spatial Resolution | Temporal Coverage | Limitations |
|---|---|---|---|---|
| `elevation` | Copernicus DEM GLO-30 (Nilgiris) / `grid.npz` | 30 m resampled to 100 m | Static DSM | DSM includes canopy height |
| `slope` | Derived (`np.gradient(elevation, 100.0)`) | 100 m | Static | Smoothed across 100 m cell |
| `vegetation_density` | ESA WorldCover 2021 (Nilgiris) / `grid.npz` | 10 m resampled to 100 m | 2021 composite | Live Sentinel-2 NDVI/NDMI not bundled offline |
| `vegetation_type` | Land-cover class mapping | 100 m | Static | Categorical lookup |
| `fuel_load` | Derived from `vegetation_type` × `vegetation_density` | 100 m | Static | Modelled proxy, not field-sampled tonnage |
| `moisture` | Modelled baseline moisture + weather offset | 100 m | Dynamic per step | Proxy for fuel dryness |
| `dist_road_m` | Distance to mapped OSM roads | 100 m | Static | Proxies human ignition accessibility |
| `temperature`, `humidity`, `wind_speed`, `wind_exposure` | Open-Meteo / `WeatherPoint` | Study-area + terrain lapse | 10-min step | **Rainfall** is unavailable in offline `weather.npz` |
| Historical ignition labels | `data/raw/history.csv` / `data/clean/grid.npz` | 100 m | 2016–2022 (`499` positive cells / `3,770` flammable) | **Synthetic demonstration labels**; verified Nilgiris historical ignitions not yet bundled |

---

## 3. Model Comparison & Validation (`outputs/models/model_01_evaluation.json`)

Evaluated with **4-fold `GroupKFold` over `16 × 16` spatial blocks** (preventing spatial leakage) and selected strictly by **PR-AUC** (`average_precision_score`), with **ROC-AUC** tiebreak (`base_rate = 0.1324`, `samples_flammable = 3770`, `positives = 499`):

| Model | PR-AUC | ROC-AUC | Brier Score | Precision (@q75) | Recall (@q75) | F1 (@q75) |
|---|---:|---:|---:|---:|---:|---:|
| **Random Forest** *(Selected)* | **0.2117** | **0.6443** | **0.1113** | **0.2174** | **0.4108** | **0.2843** |
| HistGradientBoosting | 0.2063 | 0.6255 | 0.1128 | 0.2131 | 0.4028 | 0.2788 |
| Heuristic Baseline | 0.2018 | 0.6078 | 0.1973 | 0.2057 | 0.3888 | 0.2691 |
| Logistic Regression | 0.1815 | 0.6249 | 0.1131 | 0.1888 | 0.3567 | 0.2469 |

*(Note: `xgboost` and `shap` are not installed in the Python environment; scikit-learn `HistGradientBoostingClassifier`, permutation importance, and local perturbation sensitivity are used instead.)*

### Temporal Generalisation (`<= 2020` train vs `> 2020` test, `199` test positives)
- `ROC-AUC = 0.6111`, `PR-AUC = 0.0881`, `Brier = 0.0515`, `Precision = 0.0838`, `Recall = 0.3970`, `F1 = 0.1384`.

---

## 4. Explainability & Risk Thresholds

- **Global Permutation Importance (mean PR-AUC drop on spatial folds):**
  1. `dist_road_m` (`0.0464`)
  2. `moisture` (`0.01486`)
  3. `slope` (`0.01247`)
  4. `vegetation_density` (`0.00672`)
  5. `vegetation_type` (`0.00055`)
  6. `fuel_load` (`-0.00001`)
  7. `elevation` (`-0.00465`)
- **Local Cell Explainability:** `predict_raster()` computes median-baseline perturbation contributions for the top 5 highest-risk cells.
- **Risk Categories:** `low` (`< 0.25`), `moderate` (`0.25–0.49`), `high` (`0.50–0.74`), `critical` (`>= 0.75`), `excluded` (non-flammable / burning / burned / firebreak).
- **Uncertainty & Data Quality:** Returns per-cell `uncertainty_grid` (RF vs. HGB ensemble disagreement + domain-transfer base uncertainty `0.25` when `data_quality = "real_env_synthetic_label_transfer"`).

---

## 5. Verification Status
- `python -m backend.predictive.train_model_01`: **PASS**
- `python -m pytest backend/tests/test_model_01_ignition.py -v`: **PASS** (`2 passed in 8.64s`)
- **Real-world Nilgiris accuracy:** **NOT CLAIMED / NOT TESTED** pending independent verified Nilgiris historical ignition records.
