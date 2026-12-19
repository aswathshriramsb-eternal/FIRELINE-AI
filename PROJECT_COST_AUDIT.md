# FIRELINE AI — Complete Cost, API, Dependency & Licence Audit

**Audit Date:** 2026-12-19  
**Scope:** Complete read-only audit of all external APIs, datasets, SDKs, environment variables, Python/Node dependencies, offline capability, usage limits, and licensing across the FIRELINE AI codebase. No source files were modified.

---

## 1. Executive Summary

- **Current Monetary Cost:** **\$0.00 / month** for non-commercial, hackathon, and academic research use, using only locally cached datasets and free open-data endpoints.
- **Critical Commercial Risk:** **Open-Meteo** (`api.open-meteo.com`) is **FREE FOR NON-COMMERCIAL USE** only. Commercial deployment, monetisation, or internal business use requires a paid plan (starting around €29/month) or self-hosting the AGPLv3 backend.
- **API Keys / Secrets Found in Code:** **Zero** API keys, tokens, or passwords are stored in the repository. Only one non-secret environment variable (`SEEDS`, default `20`, in `evaluate.py`) was found. No `.env`, `Dockerfile`, `docker-compose.yml`, `requirements.txt`, or `pyproject.toml` files exist.
- **Runtime Offline Capability:** Once `data/` is populated/cached, **100% of the simulation engine, FastAPI backend, predictive AI, multi-agent dispatch, and 3D React/Three.js frontend run completely offline**.

---

## 2. Complete External API & Dataset Inventory

### 2.1 Active Programmatic Integrations (`backend/geospatial/`)

| Integration / Service | Provider | Purpose & Where Used | Auth / Env Vars | Classification | Usage Limits & Pricing Conditions | Official Documentation |
|---|---|---|---|---|---|---|
| **Open-Meteo Forecast API** (`https://api.open-meteo.com/v1/forecast`) | Open-Meteo (Zippenfenig) | Fetches 48h hourly temp, RH, wind speed/dir (`data_loader.py` L94, cached locally) | None (non-commercial) | **FREE FOR NON-COMMERCIAL USE** (Paid for commercial) | Non-commercial free tier: 10,000 calls/day, 5,000/hr, 600/min. Commercial plans start ~€29/mo (1M calls) or €99/mo (5M calls); AGPLv3 self-hostable. | https://open-meteo.com/en/terms |
| **Copernicus DEM GLO-30 (AWS Open Data)** (`https://copernicus-dem-30m.s3.amazonaws.com/`) | European Union / ESA / Airbus via AWS Open Data | 30 m Digital Surface Model COG GeoTIFF range reads (`data_loader.py` L29, `district_loader.py` L46–47) | None | **FREE AND OPEN SOURCE** (Open Data) | No per-request API fee; public AWS S3 Open Data bucket. Commercial & non-commercial allowed with attribution. | https://registry.opendata.aws/copernicus-dem/ |
| **ESA WorldCover 2021 v200 (AWS Open Data)** (`https://esa-worldcover.s3.eu-central-1.amazonaws.com/`) | ESA WorldCover Consortium via AWS Open Data | 10 m land-cover COG GeoTIFF range reads (`data_loader.py` L34, `district_loader.py` L50) | None | **FREE AND OPEN SOURCE** (CC BY 4.0) | Free commercial & non-commercial use under CC BY 4.0 with required attribution. | https://registry.opendata.aws/esa-worldcover/ |
| **OpenStreetMap Overpass API** (`overpass-api.de`, `lz4.overpass-api.de`, `overpass.private.coffee`, `maps.mail.ru`) | FOSSGIS / Community Mirrors | Extracts Nilgiris district boundary, towns, roads, rivers, accommodations (`district_loader.py` L37–40, cached locally) | Custom `User-Agent` header | **FREE WITH USAGE LIMITS** | Community-run; ~2 concurrent slots/IP, soft caps (~10,000 queries or ~1 GB/day depending on load; HTTP 429 on excess). Discouraged for live production apps. | https://wiki.openstreetmap.org/wiki/Overpass_API |
| **OpenStreetMap Nominatim API** (`https://nominatim.openstreetmap.org/search`) | OpenStreetMap Foundation | Geocoding fallback (`district_loader.py` L43, `User-Agent` set) | Custom `User-Agent` header | **FREE WITH USAGE LIMITS** | Strict max **1 request/second**; bulk geocoding and autocomplete-as-you-type are prohibited. | https://operations.osmfoundation.org/policies/nominatim/ |

### 2.2 Referenced / Non-Integrated Portals (`dataset_inventory.json`, `DataSourcesView.tsx`)

| Portal / Service | Provider | Status in Project | Auth Needed (if integrated) | Classification | Conditions | Official Documentation |
|---|---|---|---|---|---|---|
| **NASA FIRMS** (`firms.modaps.eosdis.nasa.gov`) | NASA EOSDIS | Metadata/UI link only (`not_downloaded_api_key_required`) | Free `MAP_KEY` (email registration) | **FREE WITH USAGE LIMITS** | 100% free; rate-limited to 5,000 transactions per 10-minute interval. | https://firms.modaps.eosdis.nasa.gov/api/ |
| **Copernicus Data Space Ecosystem (CDSE)** (`dataspace.copernicus.eu`) | EU / ESA / T-Systems | Metadata/UI link only | Free registration & OAuth token | **FREE WITH USAGE LIMITS** | Core Sentinel data free; rolling 30-day download quotas (throttled if exceeded); optional paid compute credit top-ups (e.g. openEO beyond 10k free monthly credits). | https://dataspace.copernicus.eu/ |
| **USGS EarthExplorer** (`earthexplorer.usgs.gov`) | U.S. Geological Survey | Metadata reference only | Free USGS ERS account for bulk downloads | **FREE AND OPEN SOURCE** (Public Domain) | USGS public-domain Earth observation data; no monetary cost. | https://earthexplorer.usgs.gov/ |
| **TN Forest Fire Control Centre & TN Forest Dept** (`tnforestfire.com`, `forests.tn.gov.in`) | Tamil Nadu Forest Dept | Metadata reference only (no public bulk API) | N/A | **UNKNOWN / NEEDS VERIFICATION** | Reference portals only; no documented open REST/GeoJSON API terms or automated access policy verified. | https://tnforestfire.com/ |

### 2.3 Cloud Hosting, AI Model Providers & Map Tiles

- **External AI Model Providers (OpenAI, Anthropic, Google Gemini, Hugging Face, etc.):** **None.** All predictive AI (`backend/predictive/`) runs locally via NumPy / Scikit-learn.
- **Paid Map Tile Services (Mapbox, Google Maps, MapTiler, ESRI):** **None.** 3D terrain and overlays are rendered locally via Three.js / React Three Fiber from cached DEM and GeoJSON/NPZ files.
- **Cloud Hosting / Deployment Configs:** **None.** The app runs locally on `127.0.0.1:8005` (FastAPI + static `frontend/dist/`).

---

## 3. Complete Dependency Inventory

### 3.1 Frontend (`frontend/package.json`)

| Package | Version | Role | Licence / Classification |
|---|---|---|---|
| `react`, `react-dom` | `^19.1.0` | UI framework | **FREE AND OPEN SOURCE** (MIT) |
| `three` | `^0.187.0` | WebGL 3D engine | **FREE AND OPEN SOURCE** (MIT) |
| `@react-three/fiber` | `^9.8.2` | React Three.js renderer | **FREE AND OPEN SOURCE** (MIT) |
| `@react-three/drei` | `^10.7.9` | R3F helpers | **FREE AND OPEN SOURCE** (MIT) |
| `plotly.js-dist-min` | `^3.0.1` | Analytics charts (bundled locally) | **FREE AND OPEN SOURCE** (MIT) |
| `lucide-react` | `^0.511.0` | Icons | **FREE AND OPEN SOURCE** (ISC) |
| `tailwindcss`, `@tailwindcss/vite` (dev) | `^4.1.7` | Styling | **FREE AND OPEN SOURCE** (MIT) |
| `typescript`, `vite`, `@vitejs/plugin-react`, `@types/*` (dev) | `~5.8.3` / `^6.3.5` | Build & typechecking | **FREE AND OPEN SOURCE** (Apache-2.0 / MIT) |

### 3.2 Backend Python Imports (Extracted from AST across `backend/` & root `*.py`)

> **Note:** No `requirements.txt` or `pyproject.toml` is present in the repository; packages are installed in the local Python 3.12 environment.

| Package | Purpose | Licence / Classification |
|---|---|---|
| `fastapi`, `pydantic`, `uvicorn` | Local REST API & ASGI server | **FREE AND OPEN SOURCE** (MIT) |
| `numpy`, `scipy`, `pandas` | 64×64 grid physics, arrays, stats | **FREE AND OPEN SOURCE** (BSD-3-Clause) |
| `scikit-learn` (`sklearn`) | Predictive risk models | **FREE AND OPEN SOURCE** (BSD-3-Clause) |
| `rasterio`, `pyproj`, `shapely` | COG reading, UTM/WGS84 reprojection, geometry | **FREE AND OPEN SOURCE** (BSD-3-Clause / MIT) |
| `Pillow` (`PIL`) | Raster/image utilities | **FREE AND OPEN SOURCE** (HPND / MIT-CMU) |

**Subscription / Paid Account Dependencies:** **Zero** among all Python and npm packages.

---

## 4. Offline Capability Breakdown

| Subsystem | Runs Offline? | Requires Internet? | Requires API Keys? | Notes |
|---|---|---|---|---|
| Core 64×64 wildfire CA (`fire_engine.py`) | **Yes** | No | No | Pure local NumPy |
| Predictive AI & Firefighting Agents | **Yes** | No | No | Local Scikit-learn / NumPy heuristics |
| FastAPI backend & 3D React/Three.js UI | **Yes** | No | No | `frontend/dist/` & `plotly.js-dist-min` bundled locally; `index.html` has zero CDN links |
| Cached Nilgiris DEM, WorldCover & OSM layers | **Yes** | No (once cached) | No | Reads `data/processed/nilgiris/` and `data/processed/nilgiris_district/` |
| Initial / Fresh Data Acquisition (`data_loader.py`, `district_loader.py`) | No | **Yes** | No (for current endpoints) | Needed only if `data/` cache is deleted or a new region is downloaded |
| Future NASA FIRMS / CDSE Live Integration | No | **Yes** | **Yes** (free registration) | Not currently active; requires `MAP_KEY` (FIRMS) or OAuth (CDSE) |

---

## 5. Potential Hidden Costs & Operational Risks

1. **Open-Meteo Commercial Licensing Trigger:** Using `api.open-meteo.com` inside a commercial product, SaaS, or monetised service violates the free non-commercial terms and requires a paid subscription (~€29–€99+/month) or self-hosting.
2. **Public Overpass / Nominatim IP Blocking:** Running `district_loader.py` repeatedly without caching or exposing live Overpass/Nominatim queries to end users can trigger HTTP 429 rate-limits or IP bans.
3. **Missing `requirements.txt` / `pyproject.toml`:** While not a monetary fee, unpinned Python dependencies create deployment/reproducibility risk across machines.
4. **Cloud Hosting Costs (Future):** If deployed off-laptop to a cloud VM/container, compute and egress costs apply (currently `$0` local).

---

## 6. Licence & Attribution Requirements

If the project or screenshots/outputs are published or redistributed, the following attributions are legally required by the upstream open-data licences:
1. **Copernicus DEM GLO-30:** Acknowledge the European Union / ESA / Copernicus Programme (*"Copernicus Digital Elevation Model (DEM) / accessed from the Registry of Open Data on AWS"*).
2. **ESA WorldCover 2021 (CC BY 4.0):** *"© ESA WorldCover project 2021 / Contains modified Copernicus Sentinel data (2021) processed by ESA WorldCover consortium."*
3. **OpenStreetMap (ODbL):** *"Data © OpenStreetMap contributors (under ODbL)"*; derivative databases distributed publicly are subject to ODbL Share-Alike.
4. **Open-Meteo (CC BY 4.0):** Visible credit & link *"Weather data by Open-Meteo.com"* wherever Open-Meteo weather data is displayed.

---

## 7. Recommendations (Replacing Paid / Rate-Limited Risks with Free Alternatives)

1. **Commercial Weather Alternative to Paid Open-Meteo:** Self-host Open-Meteo (AGPLv3) on local/owned infrastructure, or ingest free public-domain meteorological feeds (e.g., **NOAA GFS / NOMADS** or **IMD** open feeds) for commercial deployments.
2. **Bulk OSM Alternative to Public Overpass/Nominatim:** Download regional **Geofabrik `.osm.pbf`** extracts for Tamil Nadu/India (`download.geofabrik.de`, free ODbL) and process offline with `osmium`/`pyrosm` instead of hitting public Overpass/Nominatim APIs.
3. **Add `requirements.txt`:** Pin the 10 verified Python packages (`fastapi`, `uvicorn`, `pydantic`, `numpy`, `scipy`, `pandas`, `scikit-learn`, `rasterio`, `pyproj`, `shapely`, `pillow`) for reproducible offline builds.
4. **Keep Required Attributions Visible:** Retain the existing `DataSourcesView.tsx` credits and ensure Open-Meteo, Copernicus DEM, ESA WorldCover (CC BY 4.0), and OSM (ODbL) attributions remain visible in the UI.
