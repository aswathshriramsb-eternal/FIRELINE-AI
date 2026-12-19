# FIRELINE AI — Experiment Results (Honest Benchmark)

All results below were generated directly by running `python backend/tests/run_step9_experiments.py` ([step9_experiment_results.json](file:///d:/OneDrive/Documents/fireline/outputs/step9_experiment_results.json)) and `python run_all.py` ([results.json](file:///d:/OneDrive/Documents/fireline/outputs/results.json)) with identical initial conditions, ignitions, weather, and random seeds.

---

## 1. Nilgiris (Ooty–Coonoor) — Multi-Seed Real Open-Meteo Weather (`10` seeds, `nominal`)
Under the acquired Open-Meteo conditions (`11.2–12.1°C`, `63–72% RH`, `0.4–1.4 m/s` wind):

| Metric | Baseline (mean ± sd) | Optimised (mean ± sd) | Change | Wilcoxon p |
|---|---:|---:|---:|---:|
| **Burned Area (ha)** | `9.50 ± 4.91` | `8.80 ± 3.82` | **`−7.4%`** | `0.50` |
| **Containment (steps)** | `11.50 ± 2.46` | `12.10 ± 3.14` | `+5.2%` | `0.2344` |
| **Charges Used** | `2.20 ± 0.63` | `2.10 ± 0.57` | **`−4.5%`** | `1.00` |
| **Travel Distance (km)** | `21.07 ± 6.53` | `22.30 ± 8.03` | `+5.8%` | `0.1309` |
| **Assets Burned** | `0.20 ± 0.42` | `0.20 ± 0.42` | `0.0%` | `1.00` |
| **Containment Rate** | `100%` | `100%` | — | — |

*Interpretation:* In cool, humid, calm winter weather, fires self-limit within ~12 steps (`~2 h`) under both strategies (`p ≥ 0.13`, not statistically significant).

---

## 2. Nilgiris Demonstration Scenario (`ooty_coonoor_demo.json`, Dry Afternoon Wind-Shift, `seed=7`)
Overrides: `wind=9.5 m/s → 65°`, `temp=33.0°C`, `humidity=24%`, `moisture_offset=−6%`, ignitions `[[18,22],[34,44],[48,24]]`.

| Metric | Baseline | Assign-Only (Ablation) | Optimised | Optimised vs Baseline |
|---|---:|---:|---:|---:|
| **Burned Area (ha)** | `1,090.0` | `2,834.0` | `1,419.0` | **`+30.2%` (worse)** |
| **Containment (steps)** | `99` | `116` | `124` | `+25.3%` (slower) |
| **Charges Used** | `76` | `96` | `91` | `+19.7%` (more) |
| **Remaining Capacity** | `14` | `2` | `17` | `+3` |
| **Travel Distance (km)** | `189.57` | `221.75` | `247.94` | `+30.8%` |
| **Assets Burned** | `6` | `157` | `23` | `+17` |

*Honest Interpretation:* On this specific Nilgiris seed with `253` scattered ESA WorldCover built-up cells and `9.5 m/s` wind, the Optimised planner's `1 + 4·asset` weighting pulled units away from the nearest active flame head toward distant high-asset zones while the head escaped. **We report this honestly rather than tuning or cherry-picking seeds.**

---

## 3. Synthetic Benchmark (`20` paired seeds, clustered settlements, `outputs/results.json`)
- **Nominal:** Burned area `1,021.75 → 308.30 ha` (**`−69.8%`**, `p = 0.0005`), Containment `78.95 → 38.35 steps` (**`−51.4%`**, `p = 0.0006`).
- **Wind-shift Stress:** Burned area `1,742.65 → 418.80 ha` (**`−76.0%`**, `p = 0.0`), Containment `100.05 → 40.90 steps` (**`−59.1%`**, `p = 0.0003`).
