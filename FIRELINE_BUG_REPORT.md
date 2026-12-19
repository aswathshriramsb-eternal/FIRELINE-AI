# FIRELINE AI — Bug Report

## Fixed Bugs (Verified After Fix)
1. **[P2 — Fixed] Unknown `/api/*` paths returned HTTP 200 (`index.html`)**
   - **Root cause:** `serve_spa` catch-all in `backend/api/main.py` served `index.html` for missing `/api/...` routes.
   - **Fix:** Added `if full_path == "api" or full_path.startswith("api/"): raise HTTPException(status_code=404)` in `backend/api/main.py`. Verified `404 check PASS`.
2. **[P1 — Fixed] Tablet Header Clipping (`768×1024`) & Mobile Missing Tabs (`360×800`)**
   - **Root cause:** `App.tsx` enabled the 6-tab desktop `<nav>` at `md:` (`768px`) causing horizontal header clipping, while `md:hidden` mobile nav only showed 3 tabs (`Grid`, `Analytics`, `Compare`).
   - **Fix:** Changed breakpoint to `xl:` (`1280px`) and added a scrollable 6-tab bar (`Nilgiris`, `Sim Twin`, `AI Predict`, `Analytics`, `Compare`, `Docs`) for `<1280px`. Rebuilt production bundle cleanly (`tsc -b && vite build`).
3. **[P3 — Fixed] Missing accessible label on Weather Scenario `<select>`**
   - **Fix:** Added `aria-label="Weather scenario"` in `frontend/src/App.tsx`.

## Open / Remaining Bugs
4. **[P2 — Open] `Select Simulation Area` canvas click in Nilgiris District Explorer**
   - **Observed:** Clicking the center of the 3D terrain canvas in `"Click Terrain to Place 6.4 km Box"` mode did not place the 6.4 km box or trigger `/api/district/select-area`.
   - **Likely Cause:** R3F raycast click handler / pointer-event propagation or `OrbitControls` drag-threshold interaction on `DistrictTerrain`.
5. **[P3 — Open] `Mettupalayam` HTML label overlaps `Active Layer Legend` on `1280×800`**
   - **Observed:** Floating `<Html>` town label renders over the legend corner when zoomed out.
6. **[P3 — Open] `Compare Strategies` clears Seed 7 results when switching tabs**
   - **Observed:** Component local state resets on unmount when switching away from `Compare`.
