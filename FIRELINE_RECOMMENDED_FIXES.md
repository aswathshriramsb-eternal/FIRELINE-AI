# FIRELINE AI — Recommended Fixes & Next Steps

1. **[P2 — High Value] Fix `Select Simulation Area` 3D Click Placement (`DistrictExplorer3D.tsx`):** Investigate why clicking `DistrictTerrain` in `selectAreaMode` did not trigger `onSelectArea` in browser testing (check `e.delta` drag threshold or `OrbitControls` event capture) and add a fallback coordinate input in `GeographicControls.tsx`.
2. **[P2] Wire Models 01–12 Endpoints into Frontend Views:** Surface `/api/model01/*`–`/api/model12/*` and `/api/intelligence/*` in dedicated sub-panels inside `AI Predictions`, `Analytics`, and `Simulation Twin` so all 12 backend models are interactively inspectable in the browser.
3. **[P2] Persist `CompareView` State in `App.tsx`:** Lift last comparison result into `App.tsx` state so switching tabs does not clear Seed 7 / batch charts.
4. **[P3] Bundle Size & UI Polish:** Lazy-load `plotly.js-dist-min` only when entering `Analytics`/`Compare` to eliminate the `> 2500 kB` chunk warning, and set `zIndexRange` / occlusion on `<Html>` town labels so `Mettupalayam` does not overlap the legend.
5. **[Blocker — External] Acquire Historical Nilgiris Fire Perimeters & Android SDK:** Import time-stamped NASA FIRMS / TN Forest Fire perimeters for real-world calibration of Models 01–03, and compile `FIRELINE-ALERT/android-app/` on a workstation with Android Studio / SDK 35.
