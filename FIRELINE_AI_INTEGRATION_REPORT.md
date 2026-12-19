# FIRELINE AI — AI Integration Report

- **Registered Portfolio:** 11 models (`Model 01`–`09`, `11`, `12` in `SystemHealthView.tsx`, plus `Model 10` in `FIRELINE-ALERT/`).
- **Live Verification:** `SystemHealthView` verified `11 / 11 Verified` against `/api/models/{num}/evaluation`, displaying each model's operational status, required inputs, evaluation timestamp (when present), and documented limitations.
- **Predictive AI Separation:** `AIPredictionsView.tsx` strictly separates ignition risk and spread forecasts from active simulation state and surfaces the transparent heuristic notice when real NASA FIRMS historical fire labels are unavailable.
- **Classification:** **PASS**.
