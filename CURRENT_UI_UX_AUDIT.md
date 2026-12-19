# FIRELINE AI — Current UI/UX Audit

## Strengths Observed
- Real 3D WebGL Digital Twin (`Three.js` + `R3F`) with Nilgiris DEM terrain, instanced vegetation, and live cellular automata updates.
- Clean **NEXUS COMMAND** dark navy/graphite colour palette (`#080D19`, `#111827`, `#1B2638`, `#20C5E8`, `#F47738`) and collapsible left sidebar.
- Real-data CSV/JSON export and transparent AI limitation reporting.

## UI/UX Gaps Identified for Transformation
1. **No Dedicated `Overview` Landing Workspace:** Opening directly into the dense 64×64 simulation workspace hides cross-system operational status (AI readiness, incidents, active scenario, quick navigation) from first-time users and judges.
2. **Vertical Crowding in Right Simulation Panel:** `Controls`, `Weather Overrides`, `Cell Inspector`, and `Fleet Units` are stacked vertically in a `316px` sidebar, forcing excessive scrolling during live demonstrations.
3. **Missing Spatial Context on 3D Viewport:** Wind direction/speed (`m/s`, `°`) and grid scale (`6.4 km / 100 m`) are not overlaid on the 3D viewport where eyes are focused.
4. **No Global Keyboard Command Palette (`Ctrl+K`):** Multi-page intelligence platforms (Linear/Vercel/Palantir) benefit from instant keyboard-driven navigation and action triggers.
5. **Inline Component Styling Drift:** Individual pages define ad-hoc card/badge styles instead of sharing standardised `NexusCard`, `NexusBadge`, `NexusButton`, and `NexusConfirmModal` primitives.
