# NEXUS COMMAND — Design System Specification

## 1. Colour Tokens (`frontend/src/index.css`)

| Token | Hex | Semantic Role |
|---|---|---|
| `--color-obsidian` | `#080D19` | Deep canvas & workspace background |
| `--color-charcoal` | `#111827` | Sidebar, header, & structural chrome |
| `--color-panel` | `#1B2638` | Primary data cards & inspector panels |
| `--color-elevated` | `#243247` | Popovers, command palette, active elevated surfaces |
| `--color-line` | `#273549` | `1px` structural hairline borders |
| `--color-electric` | `#246BCE` | Primary navigation & active action triggers |
| `--color-agent` | `#20C5E8` | Active systems, live telemetry, & firefighting units |
| `--color-fire` | `#F47738` | Active wildfire incidents & fire metrics |
| `--color-depot` | `#E9AC45` | Warnings, weather overrides, & attention states |
| `--color-risk` | `#9675E8` | AI risk intelligence & predictive analytics |
| `--color-ink` | `#EDF2FA` | Primary high-contrast text |
| `--color-muted` | `#96A3B7` | Secondary labels, units, & metadata |

## 2. Typography & Spacing
- **Font Stack:** `Inter`, `IBM Plex Sans`, `Manrope`, `system-ui`, `sans-serif` with `.tabular-nums` on all live telemetry, coordinates, and charts.
- **Iconography:** Unified `lucide-react` (`14px`–`16px` inside controls, `20px` in section headers).
- **Reusable Primitives (`frontend/src/components/ui/NexusUI.tsx`):** `NexusCard`, `NexusBadge`, `NexusButton`, `NexusConfirmModal`.
