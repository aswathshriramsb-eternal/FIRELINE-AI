# FIRELINE AI — Hackathon Demonstration Guide

## 1. Startup Procedure (Offline-Compatible)

```bash
# Start backend + built React frontend on port 8005
python -m uvicorn backend.api.main:app --host 127.0.0.1 --port 8005
```
Open **`http://127.0.0.1:8005`** in Chrome/Edge (1440×900 recommended).

---

## 2. Live 4-Part Demonstration Sequence

### Demo 1 — Nilgiris Multi-Scale Digital Twin
1. Click **`Nilgiris District`** in the top bar.
2. Show the real **`85.5 × 58.0 km`** district terrain (`Copernicus DEM GLO-30`, `26.7–2,554.6 m`), green administrative boundary, `1,423` roads, `2,215` waterways, and `305` OSM accommodations.
3. Open **Interactive Layers**: toggle `Elevation Colour Map` or `Slope` (show dynamic legend), note `N/A` badges for unavailable datasets (`Plantation`, `Resorts`, `Lodges`, `Public Infrastructure`).
4. Search `"Ooty"` → select a hotel → show smooth camera zoom & **Feature Inspector** (`Lat/Lon`, `Elev`, `Source: OpenStreetMap`), then click **Regional** / **Local** / **Reset Camera**.

### Demo 2 — Select Simulation Area & Fire Propagation
1. Click **Select Simulation Area**, click near Udhagamandalam/Coonoor to place the **`6.4 × 6.4 km` (`64×64 @ 100 m`)** grid box, and click **Confirm & Sim** *(or open **`Data & Docs`** → click **`Load Ooty–Coonoor Demo Scenario`** for the pre-configured dry afternoon `9.5 m/s` wind-shift demo!)*.
2. Click **Start** to run the 10-minute cellular automaton spread; point out the flickering 3D flames, wind-driven smoke plumes, charred trees, and **separate** cyan `Forecast` & violet `Ign. Risk` overlays.

### Demo 3 — Autonomous Firefighting Coordination
1. Pause and point out the 3D **Engines**, **Hand Crews**, **Helicopter**, and dashed assignment vectors.
2. Open **`Analytics`** to inspect the 3 live Plotly charts and the 6-unit Fleet Telemetry table (`status`, `lat/lon`, `completed_tasks`, `"Simplified straight-line grid movement"`).

### Demo 4 — Quantitative Strategy Comparison
1. Open **`Compare Strategies`**, click **Run Seed Comparison** (or **Run Multi-Seed Stats**).
2. Show the grouped **Baseline vs Optimised Bar Chart**, cumulative burned-area curves, and breakdown table — honestly explaining both where Optimised excels and where scattered built-up assets under extreme wind can challenge it.

---

## 3. Recovery Steps
- If the browser shows a backend error after restarting `uvicorn`, refresh the page (`F5`).
- If a 3D viewport encounters a WebGL context loss, click **Retry 3D Render** in the ErrorBoundary or switch temporarily to **2D Grid**.
