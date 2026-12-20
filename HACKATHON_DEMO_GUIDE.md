# FIRELINE AI — Hackathon Judge Demonstration Guide (`HACKATHON_DEMO_GUIDE.md`)

**Estimated Demo Duration:** 4–5 Minutes · **Offline Fallback:** 100% self-contained (`data/processed/nilgiris/` + cached Sentinel-2 & Open-Meteo).

---

## Pre-Demo Verification (1 Minute Before Judging)
1. Ensure backend (`8005`), Alert Hub (`8010`), and web UI URL are awake (note: if hosted on Render Free, visit `/api/health` and `/health` 90 seconds early to clear cold-start sleep).
2. Confirm **Overview** header shows **Operational** and **Nilgiris Real DEM + WorldCover**.

---

## Recommended Judge Walkthrough Sequence
1. **Overview (Mission Command):** Highlight live metrics (`Burned Area`, `Active Burning`, `Autonomous Fleet 6/6`) and the **Priority Vulnerable Regions (Model 04)** settlement exposure table.
2. **Nilgiris District Twin:** Switch to **Nilgiris Twin**, demonstrate `85.5 × 58 km` real Copernicus DEM + OSM roads/accommodations, and show **Select Simulation Area (6.4×6.4 km)**.
3. **Simulation Twin (`64×64`, `100 m`, `10-min` step):** Click **+1 Step** / **Play**, adjust Wind Speed or Direction to demonstrate real-time cellular automata response, and switch **3D Twin ↔ 2D Grid**.
4. **AI Intelligence Console:**
   - **Ignition & Spread (Models 01–04):** Show live ML risk score drivers (`slope`, `moisture`), Model 02 64×64 probability canvas across `30m/120m/180m`, and Byram (1959) fireline intensity (`kW/m`).
   - **Fuel & Terrain (Model 06):** Show cached **Sentinel-2 L2A** (`NDVI 0.74, NDMI 0.198`) alongside honest measurement-vs-proxy governance.
   - **Resource Dispatch (Model 05):** Show SciPy MILP assignments across fire engines, hand crews, and helicopters.
5. **Incidents & Dual Alert Preview:** Click **Emit Sim Incident (Ops + Proposed Community)**; point out the **`[DEMO / SIMULATION]`** badge, the live **FIRELINE ALERT · Mobile Preview** updating immediately with bilingual English/Tamil text, and the separate **System B Human Authorisation Gate**.
6. **Compare & Analytics:** Run **Seed Comparison** (`Seed 7`) to show quantitative burned-area and containment-time improvement (`MILP` vs `Nearest-Unit Baseline`), plus CSV/JSON export.
