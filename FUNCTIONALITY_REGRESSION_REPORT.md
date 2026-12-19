# FIRELINE AI — Functionality Regression Report

1. **Backend Automated Test Suites (`python -m pytest backend/tests FIRELINE-ALERT/backend/tests -q`):**
   - Result: **24 passed, 1 warning in 14.35s** (`22` core tests + `2` FIRELINE ALERT backend tests).
2. **Frontend Typecheck & Production Build (`npm run build` in `frontend/`):**
   - Result: `tsc -b && vite build` exited `0` (`24.33s`).
3. **Live Browser Regression (`http://127.0.0.1:8005/`):**
   - Caught and fixed React Rules of Hooks violation (`#310`) in `App.tsx`.
   - Re-verified: **0 uncaught console errors**, **0 failed network/API requests**, `+1` Step progression (`18/144` → `19/144`), `Ctrl+K` Command Palette, `Overview` telemetry, `Controls`/`Inspector`/`Fleet` right-panel tabs, and **0 horizontal overflow** at `390×844` mobile and `1440×900` desktop.
4. **Post-QA Polish:** Repositioned the floating Wind Vector & Scale HUD to `bottom-3 left-3` so it never overlaps `Scene3D`'s top-left `NILGIRIS` badge, followed by a clean `npm run build`.
