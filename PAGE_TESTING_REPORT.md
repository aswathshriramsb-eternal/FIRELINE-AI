# FIRELINE AI — Page-by-Page Testing Report (`PAGE_TESTING_REPORT.md`)

**Test Date:** 2026-12-19  
**Backend Suites (`python -m pytest backend/tests FIRELINE-ALERT/backend/tests -q`):** **24 passed, 1 warning in 12.37s**

| Page / Component | Status | Live Browser & Build Evidence |
|---|---|---|
| **Simulation Twin** (`grid`) | **Verified** | Verified streamlined top toolbar, collapsible Left `Overlays` Drawer, `Controls`/`Inspector`/`Fleet` right tabs, Scenario preset dropdown, `+1` Step (`19/144` → `20/144` HTTP 200), and HUD repositioned to `top-3 right-3` (rebuilt via `tsc -b && vite build`). |
| **Overview** (`overview`) | **Verified** | Verified split operational layout (`Top At-Risk Regions (Model 04)` + `Intelligence Workspaces`) and `Ctrl+K` / sidebar navigation. |
| **Nilgiris Twin** (`district`) | **Verified** | Verified 3D explorer, multi-scale navigation, and zero horizontal overflow on mobile (`390×844`) & desktop (`1440×900`). |
| **AI Intelligence** (`predict`) | **Verified** | Verified forecast horizon switcher, Ranked Vulnerable Regions table, and Model 01–02 & 04 panels with 0 failed API calls. |
| **Incidents** (`incidents`) | **Verified** | Verified sortable table (`Conf.` sort click), row inspection (`INC-11382_76742`), search, and status filter. |
| **Analytics** (`analytics`) | **Verified** | Verified NEXUS COMMAND Plotly time-series & distribution charts + CSV/JSON report download controls. |
| **Compare** (`compare`) | **Verified** | Verified seed/batch strategy comparison and `NexusConfirmModal` guard on clearing snapshots. |
| **System & Models** (`system`) | **Verified** | Verified `11 / 11 Verified` AI portfolio with inputs, timestamps, and limitations. |
| **Data & Docs** (`docs`) | **Verified** | Verified dataset inventory, provenance breakdown, and hackathon demonstration workflow. |
| **FIRELINE ALERT Mobile** | **Partially Working / Blocked** | Alert FastAPI + SQLite backend passed `2/2` pytest; Android APK compilation **Blocked** on host (no Android SDK/Gradle). |
