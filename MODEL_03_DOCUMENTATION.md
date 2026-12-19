# MODEL 03 — Fire Behaviour & Intensity Prediction Documentation

**Module:** `backend/predictive/model_03_behaviour.py`  
**Evaluation Artifact:** `outputs/models/model_03_evaluation.json`  
**API Endpoints:** `GET /api/model03/behaviour`, `GET /api/model03/evaluation`

---

## 1. Objective & Scientific Formulation
Model 03 estimates cell-level fire behaviour across the `64 × 64` (`100 m × 100 m`) grid without replacing `FireSimulationEngine`:

- **Byram (1959) Fireline Intensity ($\text{kW/m}$):**
  $$I_B = H \cdot w_c \cdot R$$
  where $H = 18{,}600\;\text{kJ/kg}$ (low heat of combustion), $w_c$ is consumed dry fuel mass ($\text{kg/m}^2$), and $R$ is Rate of Spread ($\text{m/s}$).
- **Byram Flame Length ($\text{m}$):** $L_f = 0.0775 \cdot I_B^{0.46}$.
- **Fire Severity Classes:** `LOW` (`< 500 kW/m`), `MODERATE` (`500–1,999 kW/m`), `HIGH` (`2,000–3,999 kW/m`), `EXTREME` (`>= 4,000 kW/m`), `NONE` (`0 kW/m`).
- **Rate of Spread (`m/min`, bounded `[0, 45]`):** Semi-empirical surface ROS modulated by moisture damping ($M_{\text{ext}} = 40\%$), wind factor (`[0.15, 4.5]`), slope factor ($\exp(3.0 \tan\phi)$), and fuel availability ratio.
- **Note:** Does **not** claim Rothermel (1972) compliance; ML intensity correction is omitted because no measured Nilgiris fireline intensity (`kW/m`) labels exist.

---

## 2. Input Provenance
- **Remotely Sensed / Derived:** `elevation` (Copernicus DEM 30 m), `slope` (DEM-derived), `veg_type` & `vegetation_density` (ESA WorldCover 10 m).
- **Scenario / Modelled:** `speed_ms`, `to_deg`, `temp_c` (elevation-lapse-adjusted), `humidity_pct`, `moisture`.
- **Literature / Assumed Parameters:** `HEAT_OF_COMBUSTION_KJ_KG = 18600`, `VEG_DRY_LOAD_KG_M2 = [0, 0.45, 1.10, 1.85, 2.60, 0.15]`, `VEG_BASE_ROS_M_MIN = [0, 3.20, 2.40, 1.50, 1.15, 0.35]`.

---

## 3. Sensitivity & Validation Results (`outputs/models/model_03_evaluation.json`)

| Sweep | Condition | Mean ROS (m/min) | Mean Intensity (kW/m) | Mean Flame Length (m) | Fuel Consumed (t/ha) |
|---|---|---:|---:|---:|---:|
| **Wind Speed** | `0 / 5 / 10 / 15 m/s` | `0.95 / 1.81 / 3.47 / 4.26` | `452.2 / 866.1 / 1659.6 / 2034.7` | `1.29 / 1.74 / 2.35 / 2.58` | `15.42` |
| **Slope** | `0° / 10° / 20° / 30°` | `1.39 / 2.36 / 4.15 / 7.87` | `666.2 / 1130.6 / 1985.5 / 3767.6` | `1.54 / 1.97 / 2.55 / 3.42` | `15.42` |
| **Moisture** | `8% / 18% / 30% / 45%` | `2.26 / 1.51 / 0.61 / 0.00` | `1216.2 / 662.6 / 194.7 / 0.0` | `2.03 / 1.54 / 0.88 / 0.00` | `17.34 / 14.15 / 10.32 / 0.00` |
| **Vegetation** | Grass / Shrub / Mixed / Dense | `5.04 / 3.78 / 2.36 / 1.81` | `417.1 / 764.8 / 803.9 / 866.1` | `1.24 / 1.64 / 1.68 / 1.74` | `2.67 / 6.53 / 10.97 / 15.42` |

- **Moisture Extinction:** At `45%` moisture (`> MEXT=40%`), all `4,096` cells are extinguished (`intensity = 0.0 kW/m`).
- **Tests:** `python -m pytest backend/tests/test_model_03_behaviour.py -v` — **2 passed in 8.08s** (sensitivity monotonicity, numerical finiteness, Byram energy identity within 3-decimal JSON rounding `< 0.2%`, and FastAPI endpoint checks).
