# FIRELINE AI — Model Validation Report (`MODEL_VALIDATION_REPORT.md`)

## 1. Scientific Validation vs Technical Verification Separation
FIRELINE AI enforces strict separation between **technical inference readiness (`12/12`)** and **real-world field/satellite validation (`0/12`)**:

| Category | What Was Validated | What Remains Incomplete |
|---|---|---|
| **Model 01 (Ignition)** | 4-fold spatial-block CV on synthetic labels (`PR-AUC 0.2117`, `Brier 0.1113`), deterministic seeded inference, NaN/bounds checks | Historical Nilgiris wildfire labels (NASA FIRMS `MAP_KEY` archive) required for real-world ROC/PR calibration |
| **Model 02 (Spread)** | Disjoint wind-shift ensemble benchmarking across `10–60 min` horizons | Multi-event real Nilgiris observed perimeter series |
| **Models 03, 04, 06, 07, 09, 12** | Unit consistency, Byram equations, CRS `0.0 m` round-trip error, graph routing, Gaussian plume monotonicity | Field fireline measurements, gravimetric dead-fuel moisture, CPCB AQI sensors, multi-year Sentinel-2 NBR series |
| **Model 05 (Optimisation)** | 20-seed Wilcoxon paired benchmarks (`69.8%` nominal / `76.0%` stress burned-area reduction, `p < 0.001`) | Road-network-constrained dispatch latency vs straight-line travel |
| **Model 10 (`FIRELINE-ALERT`)** | Backend store-and-forward + WebSocket + API-key pytest (`2/2` passing) | Android APK compilation & physical phone/emulator notification test (host lacks Android SDK) |
| **Model 11 (XAI)** | Permutation importance, perturbation sensitivity, Brier calibration bins | Ground-truth uncertainty interval validation |
