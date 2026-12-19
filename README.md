# FIRELINE AI — Autonomous Wildfire Digital Twin
**Ooty Hacks 2026 · Mission 01: THE FIRELINE**

Interactive, offline-compatible **3D Wildfire Digital Twin** and autonomous containment intelligence platform grounded in real **Nilgiris District (Ooty–Coonoor, Tamil Nadu, India)** geospatial datasets.

---

## Key Features
- **Multi-Scale Nilgiris 3D Digital Twin:** Explore the entire Nilgiris district (`85.5 × 58.0 km`, `171 × 116 @ 500 m`), zoom smoothly through **District → Regional → Local** LODs, inspect `298` towns/peaks, `1,423` roads, `2,215` waterways, and `305` OSM accommodations, or place a **`6.4 km × 6.4 km`** (`64×64 @ 100 m`) simulation box anywhere in the district.
- **Real Geospatial Grounding:** Powered by cached **Copernicus DEM GLO-30 (30 m)**, **ESA WorldCover 2021 (10 m)**, **OpenStreetMap** (`EPSG:4326 ↔ EPSG:32643`), and **Open-Meteo** operational weather.
- **Physics-Inspired Cellular Automaton Engine:** `64 × 64` grid (`4,096` cells), `100 m × 100 m` resolution, `10-minute` timesteps, `24 h` horizon, reproducible seeds, and dynamic 3D flames, perimeter glow, charred terrain/trees, and wind-driven smoke.
- **Decoupled Predictive AI:** Spatial-block CV `RandomForest` / `HistGradientBoosting` (on historical dataset) + transparent **Heuristic Baseline** (on Nilgiris while NASA FIRMS `MAP_KEY` is pending) + Monte Carlo look-ahead spread & uncertainty overlays.
- **Autonomous Multi-Agent Firefighting:** `3` Fire Engines, `2` Hand Crews, `1` Helicopter comparing **Baseline** (nearest fire), **Assign-Only** (ablation), and **Optimised** (risk-aware Hungarian allocation + crew firebreaks).
- **Interactive Layer Manager & Command Centre:** 5-category layer registry, dynamic legend, feature search, `Simulation / What-If` modes, Plotly analytics, and paired strategy comparison.

---

## Technology Stack
- **Backend:** Python `3.12`, FastAPI, Uvicorn, NumPy, Pandas, SciPy, Scikit-learn, Rasterio, PyProj, Shapely
- **Frontend:** React `19`, TypeScript, Three.js, React Three Fiber (`@react-three/fiber`), Drei (`@react-three/drei`), Tailwind CSS `v4`, Plotly (`plotly.js-dist-min`), Lucide Icons

---

## Installation & Quick Start (Offline-Compatible)

```bash
# 1. Install Python dependencies (if not already installed)
pip install numpy pandas scipy scikit-learn fastapi uvicorn rasterio pyproj shapely pillow

# 2. (Optional) Rebuild processed Nilgiris grids from cached raw files in data/raw/nilgiris*
python -m backend.geospatial.run_pipeline
python -m backend.geospatial.district_loader

# 3. Start the Digital Twin server (serves both FastAPI + built offline React app)
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8005
```

Open **`http://127.0.0.1:8005`** in your browser. All cached datasets, models, and frontend assets run **100% offline**.

To rebuild the frontend bundle after edits:
```bash
cd frontend
npm install
npm run build
```

---

## Documentation Index
- [System Architecture](file:///d:/OneDrive/Documents/fireline/docs/SYSTEM_ARCHITECTURE.md)
- [Data Documentation & Provenance](file:///d:/OneDrive/Documents/fireline/docs/DATA_DOCUMENTATION.md)
- [Simulation & AI Methodology](file:///d:/OneDrive/Documents/fireline/docs/SIMULATION_METHODOLOGY.md)
- [Experiment Results (Honest Benchmark)](file:///d:/OneDrive/Documents/fireline/docs/EXPERIMENT_RESULTS.md)
- [Test & Performance Report](file:///d:/OneDrive/Documents/fireline/docs/TEST_REPORT.md)
- [Hackathon Demonstration Guide](file:///d:/OneDrive/Documents/fireline/docs/DEMONSTRATION_GUIDE.md)
