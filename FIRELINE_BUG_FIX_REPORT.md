# FIRELINE AI — Bug & Fix Report

| Bug ID | Component | Root Cause | Fix Applied | Verification |
|---|---|---|---|---|
| `BUG-01` | `frontend/src/components/IncidentsView.tsx` | `refresh` `useCallback` included `[selected]`, triggering redundant `/api/models/08/incidents` re-fetches on every row click | Removed `selected` from `refresh` deps and used functional `setSelected((prev) => ...)` | **PASS** (`tsc -b` + live Incidents tab click-through) |
| `BUG-02` | `frontend/src/components/AnalyticsPanel.tsx` | Missing downloadable CSV/JSON simulation report export | Added `Export CSV` and `Export JSON Report` buttons using real `simState` history, metrics, and units | **PASS** (`tsc -b` + verified visible in live Analytics tab) |
| `BUG-03` | `frontend/src/components/SystemHealthView.tsx` | Model cards showed only binary status without inputs, timestamps, or limitations | Added per-model `Inputs`, `Evaluation timestamp` (when present), and documented `Limitation` cards | **PASS** (`11 / 11 Verified` rendered in live System tab) |
| `BUG-04` | `frontend/src/index.css` & `frontend/index.html` | Older slate tokens instead of dark forest command-centre palette | Updated theme tokens to `#101512`, `#151E19`, `#1B2720`, `#36B879`, `#FF623E`, `#F2B84B`, `#55A9E8`, `#F1F5F2`, `#9AA89F` | **PASS** (Verified visually in live browser QA) |
| `BUG-05` | `AnalyticsPanel.tsx` (during build) | Referenced non-existent `simState.metrics.burned_pct` | Computed percentage directly from `(simState.metrics.burned_cells / 4096) * 100` | **PASS** (`npm run build` exited `0`) |
