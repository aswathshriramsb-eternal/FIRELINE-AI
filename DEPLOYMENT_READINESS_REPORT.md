# FIRELINE AI — Deployment Readiness Report (`DEPLOYMENT_READINESS_REPORT.md`)

**Audit Date:** 2026-12-20  
**Target Platform Architecture:** Split Cloud-Ready Deployment (Vercel Hobby Frontend + FastAPI Docker/Render Simulation Backend + Independent FIRELINE ALERT Notification Hub + Android Companion APK)

---

## 1. Component Inventory & Footprint (Measured)

| Component | Path & Entry Point | Framework / Stack | Disk Footprint | Measured Live RAM |
|---|---|---|---|---|
| **Web Frontend** | [frontend/src/App.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/App.tsx) (`frontend/dist/`) | React 19, Vite 6, Tailwind v4, Three.js, Plotly | `6.10 MB` (`dist/`) | Browser client |
| **Main Simulation & AI Backend** | [backend/api/main.py](file:///d:/OneDrive/Documents/fireline/backend/api/main.py) (`app`) | Python 3.12, FastAPI 0.168.1, Uvicorn 0.57.0, NumPy, SciPy, scikit-learn, Rasterio | `37.15 MB` (`data/`) + `4.99 MB` (`outputs/`) | `203.6 MB` Working Set |
| **FIRELINE ALERT Hub** | [FIRELINE-ALERT/backend/app/main.py](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/app/main.py) (`app`) | Python 3.12, FastAPI, SQLite (`WAL`), WebSockets, httpx, cryptography | `0.57 MB` (`FIRELINE-ALERT/`) | `40.8 MB` Working Set |
| **Android App** | [MainActivity.kt](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/android-app/app/src/main/java/com/fireline/alert/MainActivity.kt) | Kotlin, Jetpack Compose, Material 3, Room, OkHttp WS, Retrofit, optional FCM | Included in `0.57 MB` | Android device |

---

## 2. Phase 4 — AI Model Deployment Audit (`outputs/models/`)

| Module | File / Implementation | Framework | Artefact Size | Warm Inference Time | RAM / CPU Notes |
|---|---|---|---|---|---|
| **Model 01 · Ignition Risk** | `model_01_ignition.joblib` (`1,686.5 KB`) + heuristic fallback | scikit-learn / Joblib | `1,686.5 KB` | `2,729.8 ms` (first call) | CPU only; cached in `PredictiveAIService` |
| **Model 02 · Spread Forecast** | `model_02_spread.joblib` (`66.6 KB`) + physics MC rollouts | NumPy + scikit-learn | `66.6 KB` | `171.0 ms` (30m) | CPU only; scales linearly with rollouts/horizon |
| **Model 03 · Fire Behaviour** | Semi-empirical Byram (1959) equations | NumPy | Eval JSON (`9.8 KB`) | `29.0 ms` | Negligible CPU/RAM |
| **Model 04 · Impact Assessment** | EPSG:32643 / OSM spatial proximity overlay | NumPy / Shapely | Sample (`330.3 KB`) | `698.4 ms` | CPU only |
| **Model 05 · Resource Optimiser** | `scipy.optimize.milp` / Hungarian solver | SciPy | Eval JSON (`1.8 KB`) | `282.4 ms` | CPU only |
| **Model 06 · Vegetation & Fuel** | Sentinel-2 L2A bands (`B04/B08/B11/SCL`) + WorldCover + VPD proxy | Rasterio + NumPy | Fuel JSON (`499.8 KB`) | `29.6 ms` | CPU only; fallback proxy when offline |
| **Model 07 · Smoke Dispersion** | Advected Gaussian-like plume + Open-Meteo PBLH/AQI | NumPy | Sample (`176.0 KB`) | `19.9 ms` | CPU only |
| **Model 08 · Detection Verifier** | Spatial-temporal clustering + NASA FIRMS CSV + manual audit | Python / CSV | Eval JSON (`0.4 KB`) | `9.6 ms` | CPU only |
| **Model 09 · Route Exposure** | OSM road network graph exposure scoring | Python / NumPy | Sample (`61.3 KB`) | `1,314.5 ms` | CPU only |
| **Model 10 · Dual Alert Comm** | FastAPI + SQLite + isolated `/ws/operations` & `/ws/community` + FCM | FastAPI / SQLite | Shared DB | `<15 ms` + delivery | Independent process (`40.8 MB`) |
| **Model 11 · XAI & Uncertainty** | Ensemble variance + permutation/feature contributions | NumPy / scikit-learn | Sample (`180.3 KB`) | `3,341.3 ms` | CPU only; slowest endpoint on cold cache |
| **Model 12 · Ecological Recovery** | Pre/post-fire delta NDVI / NBR estimates | NumPy | Sample (`263.6 KB`) | `51.6 ms` | CPU only |

**Fit for Free-Tier CPU Hosting:** Combined RAM of both Python backends (`~244.4 MB` idle/warm) fits inside `512 MB` only when careful not to run concurrent heavy batch multi-seed jobs while swapping. On Render Free (`0.1 vCPU`, `512 MB`), Models 01 and 11 may take 3–6 s cold; timeouts and fallbacks are configured.

---

## 3. Gaps Resolved During Preparation
1. Created pinned root [requirements.txt](file:///d:/OneDrive/Documents/fireline/requirements.txt) and updated [FIRELINE-ALERT/backend/requirements.txt](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/requirements.txt) with `cryptography`.
2. Added `VITE_API_BASE_URL`, `VITE_ALERT_WS_URL`, [frontend/vercel.json](file:///d:/OneDrive/Documents/fireline/frontend/vercel.json), [frontend/.env.example](file:///d:/OneDrive/Documents/fireline/frontend/.env.example), and [frontend/DEPLOYMENT.md](file:///d:/OneDrive/Documents/fireline/frontend/DEPLOYMENT.md).
3. Added configurable `CORS_ORIGINS`, `Dockerfile`, [FIRELINE-ALERT/backend/Dockerfile](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/backend/Dockerfile), [docker-compose.yml](file:///d:/OneDrive/Documents/fireline/docker-compose.yml), and [render.yaml](file:///d:/OneDrive/Documents/fireline/render.yaml).
4. Added CDSE OAuth token caching + retries (`401`/`429`/`5xx`), SQLite WAL mode + snapshot export/restore (`/api/admin/backup`, `/api/admin/restore`), Neon PostgreSQL migration scripts, and Android HTTPS/WSS URL handling in [SettingsStore.kt](file:///d:/OneDrive/Documents/fireline/FIRELINE-ALERT/android-app/app/src/main/java/com/fireline/alert/data/local/SettingsStore.kt).
