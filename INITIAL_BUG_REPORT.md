# FIRELINE AI — Initial Bug & Gap Report (Phase 1)

| ID | Severity | Location | Observed Issue |
|---|---|---|---|
| `BUG-01` | Medium | `frontend/src/components/IncidentsView.tsx` | `refresh` `useCallback` depends on `[selected]`, causing `useEffect` to re-fetch `/api/models/08/incidents` every time a user selects a different incident row. |
| `BUG-02` | Medium | `frontend/src/components/AnalyticsPanel.tsx` | No CSV or JSON simulation report export button exists despite Phase 5/7 requirements for downloadable simulation results. |
| `BUG-03` | Medium | `frontend/src/components/SystemHealthView.tsx` | Displays only `READY & VERIFIED` / `UNAVAILABLE` per model rather than surfacing operational status, input features, evaluation/output summary, and documented limitations from `/api/models/{num}/evaluation`. |
| `BUG-04` | Low | `frontend/src/index.css` & `frontend/index.html` | Theme tokens use older slate palette (`#0b0f12`, `#171d22`) instead of the requested dark forest command-centre palette (`#101512`, `#151E19`, `#1B2720`, `#36B879`, `#FF623E`, `#F2B84B`, `#55A9E8`, `#F1F5F2`, `#9AA89F`). |
| `BUG-05` | Low | `frontend/src/App.tsx` | Desktop header uses `hidden lg:flex` / `xl:hidden` breakpoint mismatch (`lg` nav vs `xl` mobile bar), which can hide or duplicate nav on `lg` (1024px) viewports! |
