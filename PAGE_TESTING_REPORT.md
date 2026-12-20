# FIRELINE AI — Page Testing Report (`PAGE_TESTING_REPORT.md`)

**Test Environment:** `http://127.0.0.1:8005/` (FastAPI serving production `frontend/dist/`) + `http://127.0.0.1:8010/` (`FIRELINE-ALERT` Dual Notification Hub).

## Live Browser QA Results (Desktop `1440×900` & Mobile `390×844`)

- **Console & Network Health:** `0` JavaScript console errors and `0` failed network requests (`HTTP >= 400`) across all tested routes.
- **Global Navigation & `Ctrl+K`:** All 9 sidebar routes verified; `Ctrl+K` Command Palette opened and closed via `Escape`.
- **Overview:** `NexusMetricStrip` (6 metrics), `Priority Vulnerable Regions (Model 04)` table, `Fleet Readiness` list, and `Platform Workspaces` rendered without clipping at `1440×900`.
- **Simulation Twin:**
  - `+1` step advanced `Step 0/144` → `Step 1/144 (T+0h 10m)`.
  - `Overlays` drawer opened and toggled `Terrain & Vegetation` accordion without overlapping the 3D/2D canvas.
  - `3D Twin` → `2D Grid` (`594×593.9 px`) → `3D Twin` switched cleanly.
- **Nilgiris Twin:** 3D district terrain, `Geographical Navigation`, and `Interactive Layers` loaded with zero overlap.
- **AI Intelligence:** All 4 sub-views (`Ignition & Spread`, `Fuel & Terrain`, `Resource Dispatch`, `Smoke, Routes & Recovery`) rendered cleanly; Model 02 64×64 spread canvas updated across `30m` / `120m` / `180m` horizons.
- **Incidents:** Model 08 verification table (`Confirm` / `Resolve`), `Sync NASA FIRMS`, and Dual Notification System A (`Operations`) & System B (`Community` geo-matching + `Approve & Dispatch`) verified end-to-end.
- **Analytics & Compare:** Time-series/distribution charts, fleet telemetry table, and `Run Seed Comparison` (Seed 7: Containment Time `−6.7%`, Charges `−33.3%`, Travel `−11.7%`) rendered cleanly in NEXUS COMMAND palette.
- **System & Models / Data & Docs:** Model 01–12 matrix probes returned `HTTP 200`, and Dataset Inventory reflected live `NASA FIRMS` `Actual Source Data (MAP_KEY Active)` + `Open-Meteo` live sync (`PM2.5 41.4 µg/m³`, `US AQI 90`, `PBLH 15 m`).
- **Responsive (`390×844`):** Confirmed zero horizontal page overflow (`body <= 390px`), horizontal pill nav scrolling worked cleanly, and mobile 3D canvas HUD overlap was fixed in `App.tsx` (`hidden sm:flex` on top-right HUD) + `Scene3D.tsx` (`max-w-[calc(100%-1.5rem)] truncate`) followed by a clean `vite build`.
