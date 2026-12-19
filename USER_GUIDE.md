# FIRELINE AI — User & Operator Guide (`USER_GUIDE.md`)

1. **Starting Locally (Offline):**
   - Run `python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8005` and open `http://127.0.0.1:8005/`.
   - *(Optional Companion Backend)* Run `python -m uvicorn app.main:app --app-dir FIRELINE-ALERT/backend --host 0.0.0.0 --port 8010`.
2. **Navigating with NEXUS COMMAND:**
   - Use the **Collapsible Left Sidebar** or press **`Ctrl + K`** to jump across `Overview`, `Simulation Twin`, `Nilgiris Twin`, `Prediction Studio`, `Env. & Fuel`, `Resource Ops`, `Smoke & Recovery`, `Incidents`, `Analytics`, `Compare`, `System & Models`, and `Docs & Guide`.
3. **Running Simulations:**
   - Choose **Nilgiris (Real)** or **Synthetic** in the header.
   - In **Simulation Twin**, click **Overlays** in the top toolbar to toggle Trees, Ignition Risk, Spread Forecast, Assets, Uncertainty, Fire Intensity, or Unit Camera Tracking.
   - Use the **Controls**, **Inspector**, and **Fleet** tabs on the right to mutate wind/temp/humidity/moisture live or click terrain cells to inspect (`Inspect`) or ignite (`Ignite`).
   - Control time via the bottom command bar (`Play/Pause`, `+1`, `Reset`, `1x–4x` speed, Scenario preset, Time Machine slider).
4. **Validating Predictions & Exporting Reports:**
   - Open **Prediction Studio** to compare Model 01 `.joblib` drivers, Model 02 spread forecasts, Model 03 Byram intensity, and **Compare Predicted vs Actual** Hindcast (`IoU`/`Brier`/`TP-FP-FN`).
   - Open **Analytics** to download real simulation CSV (`step, time_min, burned_km2, ...`) or JSON reports, and **Compare** for paired Baseline vs Optimised runs.
