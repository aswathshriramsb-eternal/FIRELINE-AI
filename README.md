# FIRELINE AI

**Autonomous Wildfire Simulation and Containment Intelligence Platform**  
*Ooty Hacks 2026 — Mission 01: THE FIRELINE · Nilgiris District (Ooty–Coonoor Corridor), Tamil Nadu, India*

---

## 1. Project Introduction

Wildfires in mountainous forest–settlement mosaics such as the **Nilgiris district** of Tamil Nadu present a coupled geospatial, meteorological, and operational challenge. Steep ghat topography accelerates upslope flame propagation, diurnal valley winds shift spread vectors across heterogeneous shola forests, grasslands, and tea/agricultural edges, and winding hill roads constrain response times for limited suppression fleets.

Conventional reactive firefighting depends on delayed manual sighting, static hazard charts, and ad-hoc nearest-unit dispatch. By the time crews reach an active perimeter, high-intensity upslope runs may already threaten settlements, accommodations, and protected forest stands.

**FIRELINE AI** addresses this gap by combining **real geospatial terrain and land-cover data**, a **discrete-time 64 × 64 wildfire propagation simulator (100 m resolution, 10-minute timestep)**, **12 decoupled physics, optimisation, geospatial, and ML intelligence modules**, **autonomous multi-agent containment benchmarking**, and a **dual emergency alert system** complete with an interactive **website-only Virtual Android Smartphone** for live demonstration without hardware installation.

---

## 2. Project Overview

FIRELINE AI is structured as a modular, offline-capable digital twin and decision-support platform with the following implemented capabilities:

- **Environmental & Geospatial Integration:** Reprojects 30 m Copernicus DEM GLO-30 elevation, aggregates 10 m ESA WorldCover 2021 land cover, maps OpenStreetMap roads/settlements/water/accommodations, interpolates Open-Meteo NWP weather & air quality, and optionally syncs ESA Sentinel-2 L2A bands (`B04/B08/B11/SCL`) and NASA FIRMS hotspot CSVs.
- **Multi-Scale Nilgiris Digital Twin:** Interactive Three.js / React Three Fiber 3D terrain at both **District scale** (`85.5 × 58.0 km`) and **Study Area scale** (`6.4 × 6.4 km`, `4,096` cells at `100 m`), including dynamic `Select Simulation Area` extraction.
- **Wildfire Propagation Engine:** Physics-inspired 8-neighbour cellular automaton advancing in 10-minute intervals with topography slope weighting, wind vector alignment, moisture extinction (`MEXT = 40%`), fuel depletion, and retardant/water suppression decay.
- **AI & Scientific Intelligence Modules (`Models 01–12`):** Ignition risk scoring, multi-horizon spread forecasting, Byram (1959) fireline intensity & rate-of-spread estimation, asset exposure assessment, MILP/Hungarian resource dispatch, vegetation/fuel dryness estimation, smoke plume modelling, hotspot clustering/verification, evacuation route exposure scoring, dual notification resilience, explainability/uncertainty diagnostics, and post-fire burn severity estimation.
- **Autonomous Containment & Benchmarking:** Simulates a 6-unit heterogeneous fleet (`3` fire engines, `2` hand crews, `1` helicopter) and executes paired deterministic comparisons (`Baseline` nearest-unit vs `Assign-Only` vs `Optimised` risk-aware allocation).
- **Dual Notification & Website Virtual Phone:** Separates **System A (Internal Operations Alerts)** from **System B (Voluntary Geo-Targeted Community Advisories)** with human authorisation gating, SQLite WAL persistence, WebSocket delivery, and an embedded browser Virtual Smartphone.

---

## 3. Key Features

### A. Digital Twin & Geospatial Intelligence
- **3D & 2D Synchronised Views:** Toggle between interactive WebGL 3D mountainous terrain (`Perspective`, `Top-Down`, `Ridge`, unit-follow cameras) and a high-contrast 2D geospatial grid canvas with scale bar and vector overlays.
- **District Explorer (`Nilgiris Twin`):** Multi-scale District → Regional → Local LOD navigation across `298` OSM places, `1,423` roads, `2,215` water features, and `305` accommodations (`data/processed/nilgiris_district/`), plus an interactive `6.4 km × 6.4 km` study-area selector.
- **Environmental Layer Suite:** Toggle elevation, slope, aspect, hillshade, vegetation classification, vegetation density, moisture, fuel load, wind exposure, AI risk, forecast perimeter, uncertainty, and vulnerable assets.

### B. Wildfire Simulation
- **Manual & Scenario Ignition:** Click-to-ignite cells directly on the terrain/grid or run reproducible scenario seeds (`nominal`, `wind_shift`, `heatwave`, `ooty_coonoor_dry_afternoon_demo`).
- **Real-Time Weather Overrides (`Simulation` / `What-If` modes):** Dynamically adjust wind speed (`0–35 m/s`), wind bearing (`0–360°`), temperature (`0–55 °C`), relative humidity (`5–100%`), and fuel moisture offset.
- **Containment & Time Machine:** Scrub recorded 10-minute simulation frames, save What-If snapshots, and evaluate burned area (`ha` / `km²`), fire perimeter (`m`), active burning cells, and asset exposure.

### C. AI & Intelligence Modules (`Models 01–12`)

Every module is implemented in `backend/predictive/` (plus `FIRELINE-ALERT/` for Model 10) and tracked truthfully in `backend/predictive/status_registry.py` (`/api/models/status`), explicitly separating technical readiness from field validation:

| # | Module | Type / Algorithm | Actual Status | Notes & Honest Scope |
|---|---|---|---|---|
| **01** | **Fire Ignition Risk Prediction** | `RandomForest` / `HistGradientBoosting` / `LogisticRegression` + Heuristic Baseline | **Implemented (Synthetic ML + Real-Terrain Heuristic)** | Trained with 4-fold spatial-block GroupKFold (`16×16` blocks) on synthetic demo labels (`real_world_accuracy_claimed=false`). Uses heuristic baseline on real Nilgiris terrain until historical FIRMS scars are imported. |
| **02** | **Wildfire Spread Forecasting** | Physics Monte Carlo Ensemble + Hybrid `HistGradientBoosting` | **Implemented (Evaluated on Synthetic Trajectories)** | Multi-horizon (`10/20/30/60+ min`) probability & arrival-time maps; CNN/ConvLSTM omitted due to absence of PyTorch/TensorFlow and historical perimeter sequences. |
| **03** | **Fire Behaviour & Intensity** | Semi-Empirical Physics (Byram 1959 identity) | **Implemented (Non-ML Physics)** | Estimates ROS (`m/min`), Byram fireline intensity (`kW/m`), flame length (`m`), and fuel consumed (`t/ha`). Does not claim Rothermel (1972) compliance or field `kW/m` calibration. |
| **04** | **Fire Impact Assessment** | Deterministic Geospatial Overlay (`EPSG:32643` / OSM) | **Implemented (Proximity & Exposure)** | Overlays current & forecast perimeters against OSM places, accommodations, roads, and protected forest. Outputs exposure scores, not confirmed physical damage. |
| **05** | **Firefighting Resource Optimisation** | `scipy.optimize.milp` & Risk-Aware Hungarian Assignment | **Implemented (Simulation Benchmark Verified)** | Allocates heterogeneous fleet with cooldown/capacity constraints and dynamic reassessment. Uses Euclidean grid distance (`100 m` cells), not turn-by-turn road routing. |
| **06** | **Vegetation & Fuel Condition** | Index Estimation (WorldCover + VPD/RH + Sentinel-2 NDVI/NDMI) | **Implemented (Optional Live CDSE OAuth Sync)** | Reads cached Sentinel-2 L2A `sentinel2_bands.npz` (`B04/B08/B11/SCL`) when synced; otherwise falls back to VPD/moisture proxy. Not direct gravimetric dead-fuel moisture. |
| **07** | **Smoke Dispersion & Air Quality** | Wind-Advected Gaussian-Like Plume + Open-Meteo AQI/PBLH | **Implemented (Simplified Estimate)** | Estimates downwind plume region and combines cached/live Open-Meteo `PM2.5` / `US AQI` / `PBLH`. Lacks upper-air soundings & in-forest CPCB probes. |
| **08** | **Fire Detection & Verification** | Spatial-Temporal Clustering + 5-State Rule Machine | **Implemented (Live FIRMS API Optional)** | Supports `UNVERIFIED → POTENTIAL → CORROBORATED → CONFIRMED_BY_AUTHORISED_SOURCE → RESOLVED`. Satellite hotspots never auto-confirm; demo events retain `is_simulation=true`. |
| **09** | **Evacuation Risk & Route Assessment** | Dijkstra Graph Routing over OSM Roads | **Implemented (Planning Demo Only)** | Compares shortest vs fire/smoke-penalised routes. Never guarantees road passability or designates a route "SAFE". |
| **10** | **Communication Resilience & Alerts** | FastAPI + SQLite WAL + Isolated WebSockets + Optional FCM | **Implemented (Backend + Web Virtual Phone; Android Source Ready)** | Powers System A Ops & System B Community approval workflow; physical Android APK compilation requires external Android Studio / SDK. |
| **11** | **Explainable AI & Uncertainty** | Permutation Importance + Perturbation Sensitivity + Variance | **Implemented (Non-SHAP Diagnostic)** | Separates prediction probability, ensemble variance, and missing-data quality flags (`shap` is not installed). |
| **12** | **Post-Fire Damage & Recovery** | USGS `dNBR` / `ΔNDVI` + Exploratory Proxy | **Implemented (Proxy Without Multi-Year Pair)** | Ready for cloud-masked pre/post satellite pairs (`sentinel2_pre_post.npz`); uses simulation burn fraction offline. |

### D. FIRELINE ALERT & Website-Only Virtual Smartphone
- **Browser-Only Virtual Android Handset (`FIRELINE ALERT` tab & `Incidents → System A`):** Eliminates APK/device setup barriers for hackathon judging via an interactive Android bezel featuring a Lock Screen, Status Bar, Notification Shade/Drawer, Dual-Tab App Inbox (**Internal Ops** & **Community Demo**), Incident Detail Screen, and backend acknowledgement sync.
- **Cross-Page Persistence:** `VirtualPhoneProvider` (`localStorage` + single app-level WebSockets `/ws/operations` & `/ws/community`) preserves history, active screen, unread count, and deduplication across all route switches.
- **Standalone Android Companion (`FIRELINE-ALERT/android-app/`):** Full Kotlin / Jetpack Compose / Room / OkHttp / FCM source project ready for Android Studio signing (`FIRELINE-ALERT/`).

### E. Analytics & Strategy Evaluation
- Real-time Plotly charts (`Burned Area km²`, `Active Burning Cells`, `Predicted Risk Distribution`), unit telemetry tables, CSV/JSON report downloads, and single-seed / multi-seed paired Wilcoxon strategy benchmarking (`Compare`).

---

## 4. System Architecture

FIRELINE AI uses a decoupled three-component service architecture:

```mermaid
flowchart TB
    subgraph Client["Web Client (React 19 + Three.js + Plotly)"]
        UI["Digital Twin & AI Console"]
        VP["VirtualPhoneProvider + localStorage"]
    end

    subgraph CoreAPI["Main Simulation & AI Backend (FastAPI · Port 8005)"]
        ENG["64x64 Cellular Automaton Engine"]
        MOD["Models 01-09, 11, 12 Services"]
        GEO["Geo Pipeline (DEM / WorldCover / OSM / CDSE / FIRMS)"]
        PRX["Notification Bridge & Proxy (/api/alert-hub/*)"]
    end

    subgraph AlertHub["FIRELINE ALERT Dual Notification Hub (FastAPI · Port 8010)"]
        WSA["System A: /ws/operations"]
        WSB["System B: /ws/community (Human Auth Gate)"]
        DB[("SQLite WAL DB + Snapshot API")]
        FCM["FCM HTTP v1 Client (Optional Env)"]
    end

    subgraph External["External Open & Free Services (Server-Side Optional)"]
        OM["Open-Meteo Weather & AQI"]
        FIRMS["NASA FIRMS (MAP_KEY)"]
        CDSE["ESA Copernicus CDSE (OAuth2)"]
    end

    UI <-->|"HTTP REST (VITE_API_BASE_URL)"| CoreAPI
    UI --- VP
    VP <-->|"WSS /ws/operations & /ws/community"| AlertHub
    CoreAPI -->|"HTTP Dispatch + Proxy"| AlertHub
    CoreAPI <-->|"Server-Side Sync + Local Cache Fallback"| External
    AlertHub <--> DB
    AlertHub -.->|"Optional Push"| FCM
```

---

## 5. Technology Stack

Verified directly against `frontend/package.json`, `requirements.txt`, `FIRELINE-ALERT/backend/requirements.txt`, `FIRELINE-ALERT/android-app/`, and backend source files:

| Technology | Purpose | Implementation Status |
|---|---|---|
| **React 19 & TypeScript 5.8** | Frontend application & strict typing | Active (`frontend/src/`) |
| **Vite 6 & Tailwind CSS v4** | Build bundling & dark GIS design system (`#101820` palette) | Active (`frontend/vite.config.ts`, `index.css`) |
| **Three.js, R3F & Drei** | 3D terrain mesh, instanced forests, fire/smoke, units | Active (`frontend/src/components/twin3d/`) |
| **Plotly (`plotly.js-dist-min`)** | Scientific analytics & strategy comparison plots | Active (`PlotlyChart.tsx`) |
| **Lucide React** | UI & GIS iconography | Active |
| **Python 3.12, FastAPI & Uvicorn** | Main simulation/AI API (`8005`) & Alert Hub (`8010`) | Active (`backend/api/main.py`, `FIRELINE-ALERT/backend/`) |
| **NumPy, SciPy & Pandas** | 64×64 vectorised CA physics, MILP/Hungarian solvers, Wilcoxon tests, weather resampling | Active (`backend/core/`, `backend/predictive/`) |
| **scikit-learn & Joblib** | Model 01 (RF/HGB/LogReg) & Model 02 (HGB) inference & persistence | Active (`outputs/models/*.joblib`) |
| **Rasterio, PyProj, Shapely & Pillow** | GeoTIFF reprojection (`EPSG:4326 ↔ EPSG:32643`), geometry clipping, forest previews | Active (`backend/geospatial/`, `backend/core/forest.py`) |
| **SQLite (WAL mode)** | Alert, incident, community subscription, delivery & audit persistence | Active (`FIRELINE-ALERT/backend/app/database.py`) |
| **PostgreSQL (`psycopg`) & Neon Schema** | External cloud DB migration path for ephemeral PaaS hosts | Migration Script & SQL Ready (`FIRELINE-ALERT/backend/migrations/`) — *driver commented/optional* |
| **WebSockets (`websockets` / FastAPI WS)** | Real-time push to browser Virtual Phone & Android foreground service | Active |
| **HTTPX & Cryptography** | Async proxy, CDSE OAuth client, FCM JWT signing | Active |
| **Kotlin, Jetpack Compose, Room, Retrofit** | Standalone Android companion client | Source Complete (`FIRELINE-ALERT/android-app/`) — *APK not built on Windows host (no Android SDK)* |
| **PyTorch / TensorFlow / SHAP / GeoPandas** | Deep spatio-temporal CNN/ConvLSTM & SHAP library | **Not Installed / Omitted** *(replaced by HGB + permutation/perturbation XAI)* |

---

## 6. Environmental Data Sources

Verified from `data/metadata/dataset_inventory.json`, `data/raw/`, `backend/geospatial/`, and `frontend/src/components/DataSourcesView.tsx`:

| Source | Data Provided | How FIRELINE AI Uses It | Spatial / Temporal Spec | Access & Limitations |
|---|---|---|---|---|
| **Copernicus DEM GLO-30** *(Cached Satellite DEM)* | Surface elevation (`1806.6–2626.7 m` in study grid; `nilgiris_district_dem_30m.tif`) | 3D terrain mesh, elevation, directional slope (`tan φ`), aspect, TPI, wind exposure | `30 m` (1 arc-sec) reprojected bilinearly to `100 m` UTM 43N | Open AWS COG mirror (`cached_local`). Baseline TanDEM-X period (2011–2015). |
| **ESA WorldCover 2021 v200** *(Satellite Land Cover)* | Discrete land-cover classification | Aggregated `10×10` pixels/cell into vegetation classes, fractional canopy density, water/urban masks, fuel-load proxy | `10 m` → `100 m` (2021 annual composite) | Open CC BY 4.0 (`cached_local`). Static 2021 baseline; does not track seasonal phenology. |
| **OpenStreetMap (Nilgiris Rel 448985)** *(Vector GIS)* | `298` places, `1,423` road segments, `2,215` water features, `305` accommodations | Asset exposure overlay (Model 04), route exposure graph (Model 09), district explorer search | Vector points/polylines | Open Overpass/Nominatim (`cached_local`). Cache lacks dedicated hospital/school tags (`KNOWN_MISSING_DATA_WARNINGS`). |
| **Open-Meteo Weather & AQI** *(NWP + Regional Air Quality)* | Temperature, RH, 10 m wind speed/direction, `PM2.5`, `PM10`, `US AQI`, `PBLH` | Interpolated to `10-min` timeline (145 steps) for fire spread & smoke context (`cached` + live `/api/realtime/sync`) | `~9–11 km` NWP point (`11.382°N, 76.742°E`), hourly | Free zero-key non-commercial API. Regional NWP point cannot resolve micro-canyon gusts or in-forest smoke probes. |
| **ESA CDSE Sentinel-2 L2A** *(Live OAuth Sync + Cached NPZ)* | Multispectral bands `B04` (Red), `B08` (NIR), `B11` (SWIR) & `SCL` cloud mask | Computes cloud-masked `NDVI` (`0.74`) & `NDMI` (`0.198`) in Model 06 (`sentinel2_bands.npz`) | `10–20 m` resampled to `64×64` study bbox, latest least-cloud 45d window | Requires free CDSE OAuth (`CDSE_CLIENT_ID` / `CDSE_CLIENT_SECRET`); falls back to VPD proxy when unconfigured. NDVI/NDMI do not directly measure dead-fuel moisture. |
| **NASA FIRMS** *(Active Hotspot Archive)* | VIIRS (`375 m`) / MODIS (`1 km`) thermal hotspots | Clustered in Model 08 (`firms_detections.csv`); live 5-day Nilgiris sync (`0` recent detections) | `375 m – 1 km`, near-real-time | Requires free `NASA_FIRMS_MAP_KEY`. Lacks multi-year labelled Nilgiris perimeter scars locally. |
| **Synthetic Demo Grid** *(Synthetic)* | Synthetic terrain, `history.csv` ignitions, trajectories | Used for standalone `Synthetic` mode comparison and Model 01/02 offline training | `64×64` (`100 m`) | Explicitly separated from Nilgiris real terrain (`real_world_accuracy_claimed=false`). |

---

## 7. Simulation Methodology

Verified directly in `backend/core/config.py`, `backend/core/forest.py`, `backend/core/fire_engine.py`, and `backend/core/agents.py`:

- **Grid & Timestep:** `GRID_SIZE = 64` (`4,096` cells), `CELL_SIZE_M = 100 m` (`1.0 ha` / `0.01 km²` per cell, `6.4 km × 6.4 km` total), `STEP_MINUTES = 10` (`HORIZON_STEPS = 144` = 24 hours).
- **Cell State Representation:** `STATE_UNBURNED (0)`, `STATE_BURNING (1)`, `STATE_BURNED (2)`, `STATE_FIREBREAK (3)`; storing elevation, directional slope, vegetation type (`0–5`), vegetation density, flammability, base/available fuel, moisture, lapse-adjusted temperature (`-6.5 °C / 1000 m`), wind exposure, fire intensity, asset mask, and road distance.
- **Spread Calculation (`FireSimulationEngine.step`):**
  1. Applies environmental lapse, humidity, wind, and moisture overrides (`f.apply_environment`).
  2. Decays suppressant wetness (`wet_t`, `wet_f`).
  3. Computes baseline cell receptivity using moisture extinction `MEXT = 40.0%` (`fm = clip(1 - eff_moist / 40.0, 0, 1)`), fuel ratio, flammability, and `P0 = 0.30`.
  4. Accumulates independent survival probabilities `keep_prob` across 8 neighbours (`DIRS`), scaling by:
     - **Wind vector:** `exp(KW * local_wind * cos_theta)` (`KW = 0.13`, clamped `[0.15, 4.5]`).
     - **Terrain slope:** `exp(KS * tan_phi) / dist` (`KS = 3.0`, `tan_phi` clipped `[-0.7, 0.7]`).
     - **Source heat:** `clip(0.70 + 0.50 * fire_intensity, 0.55, 1.20)`.
     - **Per-link ignition probability:** capped at `0.95`.
  5. Consumes `fuel_availability` across burn duration timers (`VEG_BURN_STEPS = [0, 2, 4, 7, 10, 2]` steps) and transitions extinguished cells to `STATE_BURNED`.
- **Simulation Limitations:** `100 m` / `10-min` grid resolution averages sub-cell fuel discontinuities, lacks long-range ember spotting across wide barriers, and relies on calibrated heuristics rather than empirical Nilgiris burn-plot validation.

---

## 8. AI Model Methodology Summary

| Module | Objective & Algorithm | Inputs & Preprocessing | Training / Validation Provenance | Key Limitations |
|---|---|---|---|---|
| **Model 01** (`model_01_ignition.py`) | Binary/continuous ignition risk `[0..1]`; compares LogisticRegression, RandomForest, HistGradientBoosting + heuristic | Elevation, slope, veg density/type, fuel, moisture, road dist + weather | Synthetic `history.csv` (`3,770` flammable, `499` positives); 4-fold spatial-block GroupKFold (`16×16`) → RF `ROC-AUC 0.6443`, `PR-AUC 0.2117`, `Brier 0.1113` | `real_world_accuracy_claimed=false`; elevated uncertainty on Nilgiris until real scars exist |
| **Model 02** (`model_02_spread.py`) | Multi-horizon perimeter probability (`10/20/30/60+ min`); Persistence vs MC Physics vs Hybrid HGB | Current fire state, physics prob/arrival, `3×3` & `5×5` burned neighbours, wind align, slope, fuel, moisture | Held-out `wind_shift` synthetic trajectories (zero temporal leakage); at 60 min Physics Ensemble `IoU 0.6595` (`F1 0.7941`), Hybrid `IoU 0.5955` (`Recall 0.9106`), Persistence `IoU 0.3038` | No ConvLSTM/CNN; not validated on real historical Nilgiris perimeters |
| **Model 03** (`model_03_behaviour.py`) | Rate of spread, fuel consumed, Byram `I_B = H * w_c * R` (`kW/m`), flame length | `H = 18,600 kJ/kg`, veg dry-load & base ROS arrays, moisture, slope, wind | Physics identity (`NON-ML`) verified via sensitivity tests | Assumes homogeneous cell fuel loads; uncalibrated in field |
| **Model 04** (`model_04_impact.py`) | Separate `current_exposure`, `forecast_exposure`, `potential_damage_estimate`, `data_uncertainty` | Model 02 perimeter + OSM/WorldCover assets projected via `EPSG:32643` | Spatial overlay (`NON-ML`) | Proximity exposure only; hospitals/schools omitted where absent in OSM |
| **Model 05** (`model_05_optimisation.py`) | Fleet allocation (`scipy.optimize.milp` / Hungarian) + dynamic replanning | Unit state/cooldown/capacity, active fire intensity, asset proximity | Deterministic multi-seed simulation benchmarks | Straight-line grid travel distances |
| **Models 06–09, 11–12** | Index dryness, Gaussian smoke plume, hotspot verification, Dijkstra OSM route exposure, perturbation XAI, USGS `dNBR` proxy | Sentinel-2 bands / VPD, Open-Meteo AQI/PBLH, FIRMS CSV, OSM roads | Deterministic physics / rule machines / calibration diagnostics | Summarised in `backend/predictive/status_registry.py` & `KNOWN_LIMITATIONS.md` |

---

## 9. Project Structure

```text
FIRELINE-AI/
├── backend/
│   ├── api/
│   │   └── main.py                     # FastAPI entry point (:8005), REST endpoints, alert proxy, SPA static host
│   ├── core/
│   │   ├── agents.py                   # 6-unit firefighting fleet & baseline / assign_only / optimised planners
│   │   ├── compare.py                  # Deterministic single-seed & multi-seed Wilcoxon comparison engine
│   │   ├── config.py                   # 64x64 grid constants, vegetation tables, .env/.env.local loader
│   │   ├── dual_alerts_bridge.py       # Incident/impact extractor & dispatch bridge to port 8010
│   │   ├── environment.py              # Weather timeline & scenario weather overrides
│   │   ├── fire_engine.py              # Vectorised 8-neighbour cellular automaton engine
│   │   ├── forest.py                   # VirtualForest state container & preview renderer
│   │   ├── intelligence.py             # NASA FIRMS CSV sync, smoke/evac/alert helper primitives
│   │   ├── risk_model.py               # FireRiskModel loader & heuristic fallback
│   │   └── session.py                  # Stateful simulation session & saved What-If snapshots
│   ├── geospatial/
│   │   ├── area_extractor.py           # Dynamic 6.4x6.4 km EPSG:32643 clipping from district DEM
│   │   ├── coordinate_transform.py     # Bijective (row,col) <-> UTM43N <-> WGS84 transforms
│   │   ├── data_loader.py              # Copernicus DEM, WorldCover, Open-Meteo, inventory loader
│   │   ├── district_loader.py          # 85.5x58 km Nilgiris district DEM + OSM cache builder
│   │   ├── grid_mapper.py              # Unified 64x64 Nilgiris bundle builder
│   │   ├── raster_processor.py         # Rasterio GeoTIFF reprojection & resampling
│   │   ├── realtime_sync.py            # Live Open-Meteo Weather/AQI + FIRMS sync
│   │   ├── run_pipeline.py             # Offline/geospatial preprocessing CLI runner
│   │   ├── sentinel2_sync.py           # ESA CDSE OAuth2 client_credentials + Process API GeoTIFF sync
│   │   ├── terrain_processor.py        # Slope, aspect, TPI derivatives
│   │   ├── validation.py               # Geospatial integrity verification
│   │   └── vegetation_processor.py     # WorldCover 10 m -> 100 m fuel & density aggregation
│   ├── predictive/                     # Models 01-09, 11, 12, status_registry.py & training scripts
│   └── tests/                          # Unit, integration, physics, deployment & model test suites
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── twin3d/                 # Three.js / R3F TerrainMesh, ForestInstances, FireAndSmoke3D, Scene3D, DistrictExplorer3D
│   │   │   ├── ui/NexusUI.tsx          # Shared dark GIS primitives (MetricStrip, PageHeader, Card, Badge, Button)
│   │   │   ├── AIIntelligenceHub.tsx   # Unified AI workspace (Models 01-07, 09, 12)
│   │   │   ├── AnalyticsPanel.tsx      # Telemetry charts & CSV/JSON export
│   │   │   ├── CompareView.tsx         # Paired strategy benchmark & Wilcoxon UI
│   │   │   ├── DataSourcesView.tsx     # Authoritative dataset inventory & CDSE/FIRMS sync controls
│   │   │   ├── DualNotificationConsole.tsx # System A/B management & embedded virtual device
│   │   │   ├── FirelineAlertWorkspace.tsx  # Judge demonstration workspace for Virtual Smartphone
│   │   │   ├── ForestCanvas.tsx        # 2D 64x64 interactive simulation canvas
│   │   │   ├── IncidentsView.tsx       # Model 08 incident feed & verification table
│   │   │   ├── OverviewView.tsx        # Command dashboard & Model 04 priority exposed regions
│   │   │   ├── SystemHealthView.tsx    # Truthful 12-model status matrix
│   │   │   └── VirtualSmartphone.tsx   # Interactive Android phone mockup (Lock/Drawer/Home/Detail)
│   │   ├── context/VirtualPhoneContext.tsx # App-level persistent notification store & WS manager
│   │   ├── env/                        # Client-side 64x64 environmental grid & layer definitions
│   │   ├── layers/layerRegistry.ts     # 5-category centralized geographical layer registry
│   │   ├── api.ts                      # REST client with VITE_API_BASE_URL prefixing
│   │   └── App.tsx                     # Root workspace shell, Simulation Twin, Ctrl+K & header
│   ├── .env.example
│   ├── DEPLOYMENT.md
│   ├── package.json
│   └── vercel.json                     # Vercel SPA rewrite & security headers
├── FIRELINE-ALERT/
│   ├── android-app/                    # Standalone Kotlin + Jetpack Compose Android project
│   ├── backend/                        # Standalone Dual Alert FastAPI server (:8010), SQLite WAL, Postgres migrations
│   └── documentation/                  # Android build & setup guides
├── data/                               # Cached raw & processed Nilgiris/district/synthetic geospatial data
├── outputs/                            # Trained .joblib artefacts, evaluation JSONs, experiment benchmarks
├── docs/                               # Deep technical documentation (architecture, methodology, benchmarks)
├── .env.example / .env.staging.example / .env.production.example
├── .python-version                     # Pins Python 3.12 for binary geospatial wheels
├── Dockerfile / docker-compose.yml / render.yaml
├── requirements.txt
└── README.md
```

---

## 10. Installation and Local Setup

### Prerequisites
- **Python 3.12** (tested on `3.12.10`; pinned in `.python-version`)
- **Node.js 20+** and `npm` *(required only if modifying/rebuilding the React frontend)*
- **Git**

### Windows PowerShell Setup

```powershell
# 1. Clone repository
git clone https://github.com/aswathshriramsb-eternal/FIRELINE-AI.git
cd FIRELINE-AI

# 2. Create and activate Python virtual environment
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 3. Install backend & alert hub Python dependencies
pip install --upgrade pip
pip install -r requirements.txt
pip install -r FIRELINE-ALERT\backend\requirements.txt

# 4. Copy local environment template (optional keys; defaults work offline)
Copy-Item .env.example .env

# 5. Build frontend bundle (only needed once or after frontend edits)
Push-Location frontend
npm install
npm run build
Pop-Location
```

### Linux / macOS Setup

```bash
git clone https://github.com/aswathshriramsb-eternal/FIRELINE-AI.git
cd FIRELINE-AI
python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
pip install -r FIRELINE-ALERT/backend/requirements.txt
cp .env.example .env
cd frontend && npm install && npm run build && cd ..
```

### Running the Full System Locally

Open **two terminals** (both run completely offline using cached Nilgiris data and SQLite):

```powershell
# Terminal 1 — Start FIRELINE ALERT Dual Notification Hub (port 8010)
python -m uvicorn app.main:app --app-dir FIRELINE-ALERT/backend --host 0.0.0.0 --port 8010

# Terminal 2 — Start FIRELINE AI Simulation & Web UI Server (port 8005)
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8005
```

Open **`http://127.0.0.1:8005/`** in your browser. *(Optional development mode: run `npm run dev` inside `frontend/` on port `5173`, updating `vite.config.ts` proxy target or running FastAPI on `8000` if desired.)*

To regenerate processed Nilgiris grids from cached raw files in `data/raw/`:
```powershell
python -m backend.geospatial.run_pipeline
python -m backend.geospatial.district_loader
```

---

## 11. Environment Variables and API Configuration

All secrets stay strictly server-side in `.env` (gitignored) or cloud host Secrets dashboards. Never commit `.env` or expose keys in `frontend/`. Templates exist in [`.env.example`](.env.example), [`.env.staging.example`](.env.staging.example), [`.env.production.example`](.env.production.example), and [`frontend/.env.example`](frontend/.env.example).

| Variable | Location | Purpose & Credentials Source |
|---|---|---|
| `NASA_FIRMS_MAP_KEY` | Backend (`8005`) | Optional free key from [NASA FIRMS](https://firms.modaps.eosdis.nasa.gov/api/area/) for live hotspot CSV downloads |
| `CDSE_CLIENT_ID`, `CDSE_CLIENT_SECRET` | Backend (`8005`) | Optional free OAuth2 client from [Copernicus Data Space](https://dataspace.copernicus.eu/) Dashboard → User Settings → OAuth Clients |
| `CDSE_TOKEN_URL`, `CDSE_PROCESS_URL` | Backend (`8005`) | CDSE OIDC & Sentinel Hub Process endpoints (defaults set in `sentinel2_sync.py`) |
| `CORS_ORIGINS` | Both Backends | `*` locally; exact Vercel `https://<app>.vercel.app` origin in production |
| `FIRELINE_ALERT_URL`, `FIRELINE_ALERT_PUBLIC_URL` | Backend (`8005`) | Server-to-server URL (`8010`) and public browser WebSocket origin |
| `FIRELINE_ALERT_DB` | Alert Hub (`8010`) | SQLite database path (`/data/fireline_alerts.db` in Docker volumes) |
| `DATABASE_URL` | Migration Script | Target PostgreSQL URL when running `migrate_sqlite_to_postgres.py` (optional `psycopg[binary]`) |
| `FIRELINE_ALERT_API_KEY`, `FIRELINE_OPERATIONS_TOKEN`, `FIRELINE_APPROVER_TOKEN`, `FIRELINE_DEVICE_REG_TOKEN` | Both / Alert Hub | Optional access-control tokens; leave empty for open local/hackathon web demo |
| `FIREBASE_SERVICE_ACCOUNT_JSON` | Alert Hub (`8010`) | Optional Firebase Spark HTTP v1 service account path/JSON for physical Android push |
| `FIRELINE_PUBLIC_WARNING_AUTHORISED` | Alert Hub (`8010`) | Safety lock (`false` by default) preventing real public emergency broadcast |
| `VITE_API_BASE_URL` | Frontend (`Vercel`) | Public HTTPS origin of deployed FastAPI backend (`8005`), blank for single-origin deploy |
| `VITE_ALERT_WS_URL` | Frontend (`Vercel`) | Optional direct `wss://.../ws/community` override |

---

## 12. Live Deployment Architecture

Deployment manifests and guides are prepared in [`render.yaml`](render.yaml), [`Dockerfile`](Dockerfile), [`FIRELINE-ALERT/backend/Dockerfile`](FIRELINE-ALERT/backend/Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`frontend/vercel.json`](frontend/vercel.json), and [`DEPLOYMENT_GUIDE.md`](DEPLOYMENT_GUIDE.md):

```mermaid
flowchart LR
    V["Vercel Hobby (frontend/)"] -->|"HTTPS + VITE_API_BASE_URL"| R1["Render Free: fireline-ai-backend (:8005)"]
    V -->|"WSS /ws/operations & /ws/community"| R2["Render Free: fireline-alert-hub (:8010)"]
    R1 -->|"FIRELINE_ALERT_URL"| R2
    R2 -->|"Snapshot /api/admin/backup or Neon SQL"| PG["Neon Free PostgreSQL / Docker Volume"]
```

- **Vercel Hobby (`frontend/`):** Set Root Directory to `frontend`, Build Command `npm run build`, Output `dist`, and `VITE_API_BASE_URL` pointing to your Render backend URL. Subject to Vercel's non-commercial Hobby terms (`100 GB` transfer/mo).
- **Render Free (`render.yaml`):** Deploys both Python 3.12 services (`plan: free`). **Honest Limitations:** Free web services have `512 MB` RAM, spin down after `15 minutes` idle (`~60 s` cold wake), share `750` hours/month per workspace, and wipe local SQLite files on restart/sleep unless persisted via `docker-compose.yml` volumes, `/api/admin/backup` snapshots, or external PostgreSQL migration (`FIRELINE-ALERT/backend/scripts/migrate_sqlite_to_postgres.py`).

---

## 13. FIRELINE ALERT Virtual Smartphone Demonstration

Judges can evaluate the complete alert workflow directly inside the browser without installing an APK:

1. Open the website and open **FIRELINE ALERT** in the left navigation bar (or click **Simulation Twin** to watch automatic simulation triggers).
2. Observe the **Virtual Android Handset** (`VirtualSmartphone.tsx`): punch-hole camera, live status bar (`5G`, Wi-Fi/offline indicator, battery, stream badge `LIVE WS` / `DEMO MODE` / `DISCONNECTED`), and Lock Screen.
3. Click **Trigger Simulated Fire** or **Send Test Notification**:
   - The main backend (`8005`) extracts live coordinates and impact metrics and dispatches an incident to `FIRELINE-ALERT` (`8010`), which persists it in SQLite and pushes it over WebSocket (`/ws/operations`) + queues a `PROPOSED` System B advisory.
4. Click **Open Notification** (or unlock / pull down the **Notification Shade**) to inspect **INTERNAL OPS** vs **COMMUNITY** tabs, `[DEMO / SIMULATION]` tags, WGS84 coordinates, and click **Acknowledge Alert** (`POST /api/alert-hub/api/alerts/{id}/acknowledge`).
5. Navigate across **Simulation Twin**, **Overview**, and **Analytics**, then return to **FIRELINE ALERT**: `VirtualPhoneProvider` (`localStorage`) restores your exact device screen and history with zero duplicate notifications.

> **Important Distinction:** The website Virtual Smartphone demonstrates simulated alerts and WebSocket sync cleanly in browser UI (`UI: Virtual Preview`), while physical Android background push via FCM (`Physical Devices: WS / FCM`) is tracked separately and requires compiling `FIRELINE-ALERT/android-app/` with Firebase credentials.

---

## 14. Performance Evaluation & Verified Benchmarks

The platform evaluates both operational containment and predictive model quality under deterministic comparisons:

- **Simulation & Containment Metrics (`backend/core/compare.py`):** Burned area (`ha`, `km²`), containment time (`steps` & `minutes`), suppressant charges used, fleet travel distance (`km`), assets burned, and paired Wilcoxon signed-rank p-values across seeds.
- **Verified Experiment Observations:**
  - **Model 05 Multi-Seed Heatwave Benchmark (`outputs/models/model_05_evaluation.json`, seeds 7, 11, 19):** Optimised strategy reduced `mean_burned_ha` from `7.67 ha → 7.33 ha` and `mean_contain_steps` from `11.3 → 10.7`.
  - **10-Seed Nominal Batch (`outputs/step9_experiment_results.json`):** Optimised strategy reduced mean burned area by **`7.4%`** (`9.5 ha → 8.8 ha`, `p = 0.5`) and mean charges used by **`4.5%`** (`2.2 → 2.1`) with `100%` containment rate across both strategies; single-seed Seed 7 dry wind-shift multi-ignition stress tests exhibit trade-offs (`-30.2%` burned area delta) documented transparently in `step9_experiment_results.json`.
  - **Live Compare Default Seed 7 (`PAGE_TESTING_REPORT.md`):** Optimised improved containment time by `−6.7%`, charges used by `−33.3%`, and travel distance by `−11.7%`.
  - **Model 01 Ignition (Synthetic 4-Fold Spatial-Block CV, `model_01_evaluation.json`):** Random Forest `ROC-AUC = 0.6443`, `PR-AUC = 0.2117`, `Brier = 0.1113` (vs Logistic Regression `ROC-AUC 0.6249`).
  - **Model 02 Spread (`60-min` Held-Out `wind_shift` Rollouts, `model_02_evaluation.json`):** Physics Ensemble `IoU = 0.6595`, `F1 = 0.7941`, `burned_area_error = 1.5 ha`; Hybrid Physics+ML `IoU = 0.5955`, `F1 = 0.7419`, `Recall = 0.9106`; Persistence baseline `IoU = 0.3038`, `F1 = 0.4615`.

---

## 15. Testing and Validation

### Commands

```powershell
# Run core deployment, alert, and Sentinel-2 tests
python -m pytest FIRELINE-ALERT/backend/tests/test_alert_backend.py FIRELINE-ALERT/backend/tests/test_dual_notifications.py backend/tests/test_phase5_intelligence.py backend/tests/test_dual_alert_integration.py backend/tests/test_sentinel2_sync.py backend/tests/test_deployment_readiness.py -q

# Run full model 01-12 + twin unit test suite
python -m pytest backend/tests/ -q

# Verify TypeScript compilation & Vite production build
Push-Location frontend ; npm run build ; Pop-Location
```

### Observed Verification Status (2026-12-20)
- **Frontend Production Build (`npm run build` / `tsc -b && vite build`):** Exited `0` (`dist/` = `6.10 MB`, `0` TypeScript errors).
- **Deployment, Dual-Alert & CDSE Pytest Subset (6 files):** `13 passed, 1 warning in 12.67s`.
- **Full Model `01–12` + Twin + Alert Suite (16 files / 33 tests):** `32 passed, 1 failed` (`1m09s`) — the single failure (`backend/tests/test_model_07_smoke.py::test_gaussian_plume_symmetry_and_downwind_transport`) occurs because `open_meteo_aqi_ooty_coonoor.json` now exists on disk, causing `is_measured_aqi` to return `True` where that legacy unit test asserts `False`.
- **Live Browser & E2E Tests (`http://127.0.0.1:8005/` & `8010`):** Verified across desktop (`1440×900`) and mobile (`390×844`) with `0` console/page errors, live WebSocket `/ws/operations` dispatch & `200 OK` acknowledgement, SQLite persistence across `8010` restart, and cross-page Virtual Phone persistence.
- **Not Tested Locally:** Docker image build, remote Vercel/Render HTTPS deploy execution, and Android `.apk` Gradle compilation/device push (`docker`, `gradle`, and `adb` are not installed on this Windows host, and unit tests for the React components via Vitest/Jest are not configured).

---

## 16. Limitations and Future Development

1. **Missing Historical Wildfire Labels:** Real multi-year Nilgiris fire scar perimeters are unavailable in the local repository; Models 01 and 02 rely on synthetic label/trajectory transfer (`real_world_accuracy_claimed=false`).
2. **Physical Sensor Gaps:** No gravimetric dead-fuel moisture probes, upper-air radiosondes, or in-forest CPCB AQI stations exist locally.
3. **Simulation Simplifications:** `100 m` / `10-min` grid resolution omits long-range spotting and sub-cell crown-fire dynamics; Model 05 assumes straight-line grid travel rather than road-constrained speeds.
4. **Free-Tier Hosting & Mobile Scope:** Render Free sleeps after 15 minutes with ephemeral disk; native Android `.apk` compilation requires Android Studio and Firebase Spark credentials.

**Planned Future Enhancements:** Historical NASA FIRMS / state forest-department perimeter ingestion for genuine Nilgiris retraining, road-network speed dispatch in Model 05, managed PostgreSQL integration in `FIRELINE-ALERT/backend`, and signed Android APK distribution.

---

## 17. Responsible Use

**FIRELINE AI is a research and hackathon prototype for wildfire simulation and decision-support demonstration. Its predictions are not a substitute for verified ground observations, professional firefighting judgement, or authorised emergency-management systems.**

**Community notification demonstrations (`System B`) and `[DEMO / SIMULATION]` alerts must never be represented as official public emergency warnings (`FIRELINE_PUBLIC_WARNING_AUTHORISED` remains disabled by default).**

---

## 18. Contribution and Development

1. Fork or branch off `main` using clean feature branches (`feat/...`, `fix/...`).
2. Never commit `.env`, `.db*`, `google-services.json`, or service-account `.json` files (`.gitignore` enforces exclusions).
3. Run `npm run build` inside `frontend/` and `pytest` across affected suites before opening a pull request.
4. Keep model limitation disclosures, `[DEMO / SIMULATION]` banners, and data provenance metadata accurate whenever modifying models or datasets.

---

## 19. Acknowledgements and References

- **Copernicus DEM GLO-30:** https://dataspace.copernicus.eu/explore-data/data-collections/copernicus-contributing-missions/collections-description/COP-DEM
- **Copernicus Data Space Ecosystem (CDSE):** https://dataspace.copernicus.eu/
- **NASA FIRMS (EOSDIS):** https://firms.modaps.eosdis.nasa.gov/
- **ESA WorldCover 2021:** https://esa-worldcover.org/
- **OpenStreetMap:** https://www.openstreetmap.org/
- **Open-Meteo Weather & Air Quality API:** https://open-meteo.com/
- **Frameworks & Scientific Stack:** [FastAPI](https://fastapi.tiangolo.com/), [React](https://react.dev/), [Three.js](https://threejs.org/), [React Three Fiber](https://r3f.docs.pmnd.rs/), [SciPy](https://scipy.org/), [scikit-learn](https://scikit-learn.org/), [Rasterio](https://rasterio.readthedocs.io/)

---

## 20. Project Documentation Index

- [System Architecture](docs/SYSTEM_ARCHITECTURE.md) · [Deployment Architecture](DEPLOYMENT_ARCHITECTURE.md)
- [Simulation Methodology](docs/SIMULATION_METHODOLOGY.md) · [Data Documentation](docs/DATA_DOCUMENTATION.md)
- [Virtual Smartphone Report](FIRELINE_VIRTUAL_PHONE_IMPLEMENTATION_REPORT.md) · [Deployment Guide](DEPLOYMENT_GUIDE.md)
- [Project Feature Status](PROJECT_FEATURE_IMPLEMENTATION_STATUS.md) · [README Accuracy Audit](README_ACCURACY_AUDIT.md)
- [Hackathon Presentation Script](HACKATHON_PRESENTATION_SCRIPT.md) · [Judge Q&A](HACKATHON_Q_AND_A.md)
