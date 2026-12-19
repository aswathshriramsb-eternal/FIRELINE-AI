# FIRELINE AI — NEXUS COMMAND Design System (`DESIGN_SYSTEM.md`)

## 1. Colour Palette & Strict Semantics
| Token | Hex | Allowed Usage |
|---|---|---|
| `obsidian` | `#080D19` | Primary canvas & viewport background |
| `charcoal` | `#111827` | App header, sidebar, structural panels |
| `panel` | `#1B2638` | Content cards, tables, inspector surfaces |
| `elevated` | `#243247` | Popovers, modals, command palette, active hover surfaces |
| `line` | `#273549` | `1px` hairline structural borders |
| `electric` | `#246BCE` | Primary actions, active selections, navigation highlights |
| `agent` | `#20C5E8` | Operational status, live telemetry, fleet units, spread forecast |
| `fire` | `#F47738` | Active wildfire indicators, ignition mode, thermal metrics |
| `depot` | `#E9AC45` | Warnings, weather overrides, uncertainty indicators |
| `risk` | `#9675E8` | AI ignition risk, predictive analytics, what-if mode |
| `ink` | `#EDF2FA` | Primary readable typography |
| `muted` | `#96A3B7` | Labels, metadata, units, secondary copy |

> **Policy:** Green is NOT used as a primary branding or chrome accent anywhere in the UI. Borders use crisp `1px` hairlines without heavy glow or neon gradients.

## 2. Typography & Components
- **Typeface:** `Inter`, `IBM Plex Sans`, `Manrope`, `system-ui`; `.tabular-nums` for all live metrics, timestamps, and coordinates.
- **Iconography:** Unified `lucide-react` at `14px` (`w-3.5 h-3.5`) and `16px` (`w-4 h-4`).
- **Primitives (`frontend/src/components/ui/NexusUI.tsx`):** `NexusCard`, `NexusBadge`, `NexusPageHeader`, `NexusButton`, `NexusConfirmModal`.
