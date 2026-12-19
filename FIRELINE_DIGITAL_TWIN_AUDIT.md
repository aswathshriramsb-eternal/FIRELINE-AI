# FIRELINE AI — 3D Digital Twin Audit

- **3D Engine:** Three.js 0.187.0 + React Three Fiber + Drei, with instanced trees (`ForestInstances`), articulated vehicles (`Agents3D`), fire/smoke (`FireAndSmoke3D`), and `ACESFilmicToneMapping`.
- **Geographical Grounding:**
  - **Local Twin (`6.4 × 6.4 km` Ooty–Coonoor):** Real Copernicus DEM GLO-30 (30 m -> 100 m), ESA WorldCover 2021 (10 m -> 100 m), `EPSG:32643`, `1,806.6–2,626.7 m` elevation.
  - **Nilgiris District Explorer (`85.5 × 58 km`):** Real Copernicus DEM (`26.7–2,554.6 m`), OSM boundary, `1,423` roads, `2,215` water features, `298` places, `305` accommodations, LOD switching (`District` / `Regional` / `Local`).
- **Scope Honesty:** The full `64 × 64` fire simulation runs on the selected `6.4 × 6.4 km` study area, not the entire 2,550 km² Nilgiris district at once.
- **Known UI Issue:** Clicking terrain in `Select Simulation Area` mode on `Nilgiris District` did not place the 6.4 km selection box during the browser QA run (documented in `FIRELINE_BUG_REPORT.md`).
