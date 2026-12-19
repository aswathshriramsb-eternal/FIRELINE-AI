# FIRELINE AI — Design Research & Reference Analysis (`DESIGN_RESEARCH.md`)

**Prepared by:** Senior Product Designer & Frontend Architect  
**Date:** 2026-12-19

---

## 1. Benchmark Study Across Reference Platforms

1. **Linear (`linear.app`):**
   - *Adopted:* Keyboard-first `Ctrl+K` command palette, `1px` quiet hairline borders (`#273549`), compact sidebar navigation (`32–36px` row height), tabular metrics, and restrained `150ms` transitions.
   - *Excluded:* Minimal text-only task list density without spatial viewport focus.
2. **Vercel (`vercel.com`):**
   - *Adopted:* Operational status pills, clear primary vs secondary button contrast, disciplined page titles + contextual subtitles, and crisp monospace/tabular alignment.
   - *Excluded:* Marketing gradient hero blocks.
3. **Palantir (`palantir.com`):**
   - *Adopted:* Strict distinction between raw telemetry, simulation state, and AI predictions; contextual right-hand inspector drawers; aerospace command framing.
   - *Excluded:* Overly dense black-box multi-pane clutter that hides provenance.
4. **Mapbox (`mapbox.com`):**
   - *Adopted:* Maximum viewport allocation to interactive terrain; floating scale & orientation HUD (`Wind Vector + 6.4 km Scale`); grouped expandable layer controls rather than sprawling pill toolbars.
   - *Excluded:* Paid external vector tile dependencies.
5. **Grafana (`grafana.com`):**
   - *Adopted:* High-contrast dark time-series visualisations (`Cyan #20C5E8`, `Fire Orange #F47738`, `Electric Blue #246BCE`, `Violet #9675E8`) with explicit units (`km²`, `kW/m`, `m/s`).
   - *Excluded:* Wall-of-gauges landing screens.
6. **Stripe (`stripe.com`):**
   - *Adopted:* Clean table row rhythm, generous internal card padding, unmistakable distinction between primary/secondary/destructive actions, and clear empty/error states.
7. **NASA FIRMS (`firms.modaps.eosdis.nasa.gov`):**
   - *Adopted:* Clear coordinate precision (`°N, °E`), unambiguous distinction between simulated/unverified hotspots and confirmed fires, and thermal fire-intensity colour semantics.

---

## 2. Synthesis: Unslopping into NEXUS COMMAND
Informed by the installed `unslop` and `frontend-ui-engineering` design guidelines:
- **Quiet Chrome:** Strip scattered green/purple/rose/amber pill clutter from toolbars; keep structural surfaces in deep navy/graphite (`#080D19`, `#111827`, `#1B2638`, `#243247`) so real telemetry, terrain, and fire behaviour carry the visual weight.
- **Purpose-Built Layouts:** Give each workspace an architecture suited to its task — spatial canvas + collapsible Overlays drawer for `Simulation Twin`, sortable table + side inspector for `Incidents`, grouped telemetry + CSV/JSON export for `Analytics`, and clear heuristic/provenance callouts for `AI Intelligence`.
