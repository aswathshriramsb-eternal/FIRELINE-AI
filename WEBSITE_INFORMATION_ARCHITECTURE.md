# FIRELINE AI — Website Information Architecture (`WEBSITE_INFORMATION_ARCHITECTURE.md`)

**Design Language:** **NEXUS COMMAND** (Collapsible sidebar + `Ctrl+K` Global Command Palette + Mobile drawer)

1. **`Overview` (`OverviewView.tsx`)**: Operational status, live burned/risk/weather/fleet KPIs, Top At-Risk Regions (Model 04), and 10 workspace launch cards.
2. **`Simulation Twin` (`App.tsx` + `Scene3D.tsx` + `ForestCanvas.tsx`)**: Primary `64×64` 3D/2D simulation workspace with `3D/2D`, camera presets, collapsible Left `Overlays` Drawer, Wind Vector & Scale HUD (`top-3 right-3`), bottom command bar, and tabbed right panel (`Controls` | `Inspector` | `Fleet`).
3. **`Nilgiris Twin` (`DistrictExplorer3D.tsx` + `GeographicControls.tsx`)**: Full `85.5 × 58 km` Nilgiris 3D terrain explorer with LOD, searchable layers, feature inspector, and `6.4×6.4 km` area selector.
4. **`Prediction Studio` (`AIPredictionsView.tsx`)**: Model 01 Ignition ML, Model 02 Hybrid Spread, Model 03 Byram Fire Behaviour, Model 04 Ranked Vulnerable Regions, Spatial-Block CV, and Hindcast verification.
5. **`Env. & Fuel` (`EnvironmentalView.tsx`)**: DEM elevation/slope, Open-Meteo weather, Model 06 WorldCover & VPD dryness breakdown, and measurement vs proxy governance.
6. **`Resource Ops` (`ResourceOpsView.tsx`)**: Model 05 MILP risk-aware unit assignments, live fleet table, and `Compare` launch.
7. **`Smoke & Recovery` (`HazardsView.tsx`)**: 3-tab downstream planning workspace (`Smoke & AQI` Model 07, `Evacuation Risk` Model 09, `Post-Fire dNBR` Model 12).
8. **`Incidents` (`IncidentsView.tsx`)**: Model 08 sortable hotspot & `[DEMO / SIMULATION]` verification table + inspector.
9. **`Analytics` (`AnalyticsPanel.tsx`)**: Time-series Plotly charts, fleet telemetry, and CSV/JSON export.
10. **`Compare` (`CompareView.tsx`)**: Paired Baseline vs Optimised strategy benchmarks & snapshot management.
11. **`System & Models` (`SystemHealthView.tsx`)**: FastAPI health & Truthful Model 01–12 Status Matrix (`12/12` Inference Ready vs `0/12` Real-World Validated) + live per-model probe.
12. **`Docs & Guide` (`DataSourcesView.tsx`)**: Tabbed documentation (`Datasets & Provenance`, `Architecture`, `User Guide`, `Glossary & FAQ`).
