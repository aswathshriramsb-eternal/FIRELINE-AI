# FIRELINE AI — NEXUS COMMAND Design System (`DESIGN_SYSTEM.md`)

## 1. Colour Palette & Semantic Roles

| Token | Hex | Role |
|---|---|---|
| `obsidian` | `#080D19` | Primary canvas & deep background |
| `charcoal` | `#111827` | Navigation sidebar, header, metric strips, Plotly plot area |
| `panel` | `#1B2638` | Structured panels & drawers |
| `elevated` | `#243247` | Modals, active table rows, elevated inspectors |
| `line` | `#273549` | `1px` structural hairlines & chart gridlines |
| `ink` | `#EDF2FA` | Primary readable text |
| `muted` | `#96A3B7` | Secondary text, labels, axis ticks |
| `electric` | `#246BCE` | Primary interactions & active selections |
| `agent` | `#20C5E8` | Operational status, live sync, optimised strategy |
| `fire` | `#F47738` | Active wildfire, thermal intensity, baseline fire burden |
| `depot` | `#E9AC45` | Warnings, wind/horizon indicators, validation notices |
| `risk` | `#9675E8` | Predictive AI layers, What-If mode, ablation series |

## 2. Typography & Numeric Discipline
- **Font Stack:** `Inter, "IBM Plex Sans", Manrope, system-ui, sans-serif` (zero external CDN dependency for offline demos).
- **Hierarchy:** `18px` (`text-lg`, weight `600`) page headings; `14px` (`text-sm`, `600`) section titles; `12px` (`text-xs`) body & table cells; `10–11px` metadata & chart ticks.
- **Numeric Alignment:** `.tabular-nums` (`font-variant-numeric: tabular-nums`) enforced on every metric strip, clock, coordinate, and table column.

## 3. Reusable Primitives ([NexusUI.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/ui/NexusUI.tsx))
- `NexusPageHeader`: Title, badges, contextual description, primary/secondary actions separated by a bottom `1px` hairline.
- `NexusMetricStrip`: Single-row hairline-divided KPI bar (`grid` + `divide-x divide-line`) used across Overview, Simulation Twin, and Analytics.
- `NexusCard`, `NexusBadge`, `NexusButton` (`primary` | `secondary` | `ghost` | `danger`), `NexusEmptyState`, `NexusConfirmModal`.
- `PlotlyChart`: Unified `#111827` plot area, `#96A3B7` axes, and `#273549` gridlines.
