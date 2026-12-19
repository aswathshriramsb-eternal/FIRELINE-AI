# FIRELINE AI & FIRELINE ALERT — Zero-Cost & API Security Audit

**Audit Date:** 2026-12-19  
**Scope:** Full workspace audit across `FIRELINE AI` (`backend/`, `frontend/`, `data/`) and `FIRELINE ALERT` (`FIRELINE-ALERT/backend/`, `FIRELINE-ALERT/android-app/`).

---

## 1. Policy Compliance Summary

| Policy Rule | Status | Verification Notes |
|---|---|---|
| No paid APIs, paid SDKs, or billing activation | **COMPLIANT** | \$0.00 cost; zero paid services or billing-enabled accounts used |
| No reliance on free trials or promotional credits | **COMPLIANT** | Zero trial/credit-based cloud services integrated |
| No hardcoded/exposed API keys or personal credentials | **COMPLIANT** | Zero `.env`, `.pem`, `.key` files or hardcoded secrets in repo |
| Offline-first / local computation | **COMPLIANT** | Simulation, ML inference, FastAPI, SQLite, Room, and 3D UI all run locally |
| No silent chargeable services | **COMPLIANT** | All external endpoints are open-data or explicitly documented below |

> **Important Non-Commercial Caveat:** **Open-Meteo** (`api.open-meteo.com`) is free for non-commercial/academic/hackathon use with no API key or billing credentials. Commercial deployment would require self-hosting Open-Meteo (AGPLv3) or switching to a public-domain meteorological feed (e.g., NOAA GFS).

---

## 2. Complete Dependency Inventory

### 2.1 FIRELINE AI Frontend (`frontend/package.json`)
All frontend assets are bundled locally by Vite; `frontend/index.html` contains **zero external CDN scripts or stylesheets**.

| Package | Version | Purpose | Licence / Cost | Billing Credentials Required? |
|---|---|---|---|---|
| `react`, `react-dom` | `^19.1.0` | UI framework | MIT (Free & Open Source) | No |
| `three` | `^0.187.0` | WebGL 3D rendering engine | MIT (Free & Open Source) | No |
| `@react-three/fiber` | `^9.8.2` | React renderer for Three.js | MIT (Free & Open Source) | No |
| `@react-three/drei` | `^10.7.9` | R3F scene helpers | MIT (Free & Open Source) | No |
| `plotly.js-dist-min` | `^3.0.1` | Charts & analytics (bundled locally) | MIT (Free & Open Source) | No |
| `lucide-react` | `^0.511.0` | UI icons | ISC (Free & Open Source) | No |
| `tailwindcss`, `@tailwindcss/vite` | `^4.1.7` | Utility CSS (build-time) | MIT (Free & Open Source) | No |
| `typescript`, `vite`, `@vitejs/plugin-react` | `~5.8.3` / `^6.3.5` / `^4.4.1` | TypeScript & bundler (dev) | Apache-2.0 / MIT (Free & Open Source) | No |

### 2.2 FIRELINE AI Backend (Python 3.12)
| Package | Purpose | Licence / Cost | Billing Credentials Required? |
|---|---|---|---|
| `fastapi`, `pydantic`, `uvicorn` | Local REST API & ASGI server (`127.0.0.1:8005`) | MIT (Free & Open Source) | No |
| `numpy`, `scipy`, `pandas` | 64×64 cellular automata grid & tabular processing | BSD-3-Clause (Free & Open Source) | No |
| `scikit-learn` | Local predictive risk & spread ML models | BSD-3-Clause (Free & Open Source) | No |
| `rasterio`, `pyproj`, `shapely` | GeoTIFF reading, coordinate transforms, geometry | BSD-3-Clause / MIT (Free & Open Source) | No |
| `Pillow` | Raster/image utilities | HPND / MIT-CMU (Free & Open Source) | No |

### 2.3 FIRELINE ALERT Backend (`FIRELINE-ALERT/backend/requirements.txt`)
| Package | Version | Purpose | Licence / Cost | Billing Credentials Required? |
|---|---|---|---|---|
| `fastapi` | `>=0.115.0` | Alert REST & WebSocket server | MIT (Free & Open Source) | No |
| `uvicorn[standard]` | `>=0.30.0` | ASGI server | BSD-3-Clause (Free & Open Source) | No |
| `pydantic` | `>=2.7.0` | Schema validation | MIT (Free & Open Source) | No |
| `websockets` | `>=12.0` | WebSocket protocol support | BSD-3-Clause (Free & Open Source) | No |
| `httpx` | `>=0.27.0` | HTTP test client | BSD-3-Clause (Free & Open Source) | No |
| `pytest` | `>=8.0.0` | Automated backend tests | MIT (Free & Open Source) | No |
| `sqlite3` (Python stdlib) | Built-in | Persistent alert & queue storage | PSF / Public Domain | No |

### 2.4 FIRELINE ALERT Android App (`FIRELINE-ALERT/android-app/gradle/libs.versions.toml`)
Resolved from `google()`, `mavenCentral()`, and `gradlePluginPortal()`. Zero proprietary Google Maps SDK, Firebase/FCM, or Mapbox SDK dependencies are included.

| Dependency | Version | Purpose | Licence / Cost | Billing Credentials Required? |
|---|---|---|---|---|
| Android Gradle Plugin (`agp`) | `8.7.3` | Android build tooling | Apache-2.0 (Free & Open Source) | No |
| Kotlin / KSP | `2.0.21` / `2.0.21-1.0.27` | Language & annotation processing | Apache-2.0 (Free & Open Source) | No |
| Jetpack Compose BOM & Material 3 | `2024.11.00` | Native Compose UI | Apache-2.0 (Free & Open Source) | No |
| AndroidX Core KTX / Lifecycle / Activity Compose | `1.15.0` / `2.8.7` / `1.9.3` | Android lifecycle & Compose integration | Apache-2.0 (Free & Open Source) | No |
| AndroidX Room (`runtime`, `ktx`, `compiler`) | `2.6.1` | Offline SQLite alert persistence | Apache-2.0 (Free & Open Source) | No |
| Retrofit + Gson Converter | `2.11.0` | REST client for local alert backend | Apache-2.0 (Free & Open Source) | No |
| OkHttp | `4.12.0` | WebSocket client (`WS /ws/alerts`) | Apache-2.0 (Free & Open Source) | No |
| Kotlinx Coroutines Android | `1.9.0` | Async streams & background tasks | Apache-2.0 (Free & Open Source) | No |
| `osmdroid-android` | `6.1.20` | OpenStreetMap map view (replaces Google Maps) | Apache-2.0 (Free & Open Source) | No |
| JUnit | `4.13.2` | Unit testing | EPL-1.0 (Free & Open Source) | No |

---

## 3. External APIs, Datasets & Services Inventory

| External Service / Dataset | Where Used | Cost Conditions & Usage Limits | Billing Credentials Required? | Offline Behaviour |
|---|---|---|---|---|
| **Copernicus DEM GLO-30** (`copernicus-dem-30m.s3.amazonaws.com`) | `data_loader.py`, `district_loader.py` | Free Open Data on AWS S3; attribution required | **No** | Cached locally in `data/` |
| **ESA WorldCover 2021 v200** (`esa-worldcover.s3.eu-central-1.amazonaws.com`) | `data_loader.py`, `district_loader.py` | Free Open Data (CC BY 4.0); attribution required | **No** | Cached locally in `data/` |
| **OpenStreetMap Overpass API** (`overpass-api.de` & mirrors) | `district_loader.py` | Free with community rate limits (ODbL); `User-Agent` set | **No** | Cached locally in `data/` |
| **OpenStreetMap Nominatim API** (`nominatim.openstreetmap.org`) | `district_loader.py` | Free with max 1 req/sec policy (ODbL); `User-Agent` set | **No** | Cached locally in `data/` |
| **Open-Meteo Forecast API** (`api.open-meteo.com/v1/forecast`) | `data_loader.py` | Free for non-commercial use (10k calls/day limit); paid or self-hosted AGPLv3 required for commercial use | **No** | Cached locally in `data/` |
| **OpenStreetMap Tiles via `osmdroid`** | `IncidentMapScreen.kt` | Free community map tiles (ODbL); `User-Agent: FIRELINE-ALERT/1.0` | **No** | Shows offline notice & cached monitoring zones when disconnected |
| **NASA FIRMS / CDSE / USGS / TN Forest Portals** | `DataSourcesView.tsx` (links/metadata only) | Reference links only; not queried at runtime | **No** | N/A (not called at runtime) |

---

## 4. API Security & Secret Hygiene

- **No secrets in repository:** Verified zero `.env`, `.pem`, `.key` files and zero hardcoded API keys or tokens in `backend/`, `frontend/`, or `FIRELINE-ALERT/`.
- **Optional backend auth (`FIRELINE_ALERT_API_KEY`):** In `FIRELINE-ALERT/backend/app/main.py`, write endpoints (`POST /api/alerts`, `POST /api/alerts/queue/retry`, `POST /api/alerts/{alert_id}/acknowledge`) optionally validate an `X-API-Key` header via `hmac.compare_digest` against the `FIRELINE_ALERT_API_KEY` environment variable. Nothing is hardcoded or committed.
- **No external AI inference APIs:** All predictive models (`backend/predictive/`) execute 100% locally via Python, NumPy, and Scikit-learn.
