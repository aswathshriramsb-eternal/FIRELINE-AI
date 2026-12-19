# FIRELINE AI — UI/UX Audit (`UI_UX_AUDIT.md`)

**Audit Date:** 2026-12-19

## Identified Visual, Layout & Usability Problems in Current Build
1. **Toolbar Overcrowding on `Simulation Twin` (`App.tsx`):** 15+ multi-coloured toggle pills (`Trees`, `Ign. Risk`, `Forecast`, `Assets`, `Uncert.`, `Intensity`, `Vectors`, `Altitude`, `H: 2h`, `Track`, `Layer`, `3D/2D`, `Perspective`, `Expand`, `Panel`, `Inspect/Ignite`) compete simultaneously above the 3D canvas, compressing the viewport and breaking visual hierarchy.
2. **Inconsistent Legacy Colours:** Residual `emerald-*`, `forest`, `purple-*`, `sky-*`, and `rose-*` Tailwind utility classes conflict with the **NEXUS COMMAND** semantic palette (`#246BCE` blue, `#20C5E8` cyan, `#F47738` fire orange, `#E9AC45` amber, `#9675E8` violet) and violate the rule against green as a primary interface colour.
3. **Incident List Lacks Structured Table Density (`IncidentsView.tsx`):** Uses stacked button cards instead of a scannable, sortable table with clear columns (`Incident ID`, `Mode`, `Sources`, `Coordinates`, `Confidence`, `Observed`, `Status`).
4. **Identical Card Grids Across Distinct Pages:** `Overview`, `Compare`, `System & Models`, and `Data & Docs` share repetitive inline styling rather than using consistent page headers (`Title` + contextual subtitle + primary/secondary actions) and layout variety (split workspace, sortable tables, full-width charts).
5. **KPI Ribbon Weight in `Simulation Twin`:** 6 uniform KPI boxes above the already dense toolbar add height to the header stack instead of a sleek, single-line telemetry strip.
