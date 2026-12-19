# FIRELINE AI — Design Research & Reference Analysis (Phase 2)

## 1. Reference Platform Analysis

| Reference | Strengths to Adopt | Unsuitable Patterns to Avoid | Adaptation for FIRELINE AI (**NEXUS COMMAND**) |
|---|---|---|---|
| **Linear** (`linear.app`) | Keyboard-first `Cmd/Ctrl+K` command palette, crisp hairline borders (`1px`), restrained dark surfaces, subtle `150ms` state transitions, zero visual noise. | Ultra-sparse issue-list layout lacks spatial/map context. | Adopted `Ctrl+K` global command palette, collapsible sidebar, and `1px` `#273549` hairline panel framing. |
| **Vercel** (`vercel.com`) | Clear operational status indicators, concise tabular metrics, clean top-level workspace hierarchy, responsive mobile drawers. | Marketing hero sections and large decorative gradients. | Adopted `OPERATIONAL` status pill, tabular numerals (`tabular-nums`), and clean workspace header. |
| **Palantir** (`palantir.com`) | High-density tactical intelligence framing, strict separation between raw observations, model inferences, and operational actions. | Overly dark/black-box military styling that obscures data provenance. | Adapted into `Overview` + `AI Intelligence` + `Incidents` separation with explicit data confidence & heuristic labels. |
| **Mapbox** (`mapbox.com`) | Map-first viewport priority, floating camera/layer controls, crisp scale & orientation cues, legend clarity. | External paid vector tile dependencies. | Retained 100% offline Three.js/R3F 3D terrain + added floating **Wind Vector Compass & Scale HUD** on the 3D viewport. |
| **NASA FIRMS** (`firms.modaps.eosdis.nasa.gov`) | Clear distinction between unverified hotspot detections and confirmed fires, fire-intensity colour semantics, coordinate precision. | Legacy GIS toolbar clutter. | Applied to `IncidentsView` 5-state verification workflow and crisp `#F47738` / `#E9AC45` fire-alert semantics. |
| **Stripe** (`stripe.com`) | Disciplined typography hierarchy, generous inner panel breathing room, structured tables and actionable empty states. | Light-mode editorial landing layouts. | Applied to `CompareView`, `AnalyticsPanel`, and `NexusCard` / `NexusConfirmModal` primitives. |
| **Grafana** (`grafana.com`) | Clean dark time-series charts, restrained multi-series palette, clear unit labels (`km²`, `kW/m`, `m/s`, `min`). | Overly dense multi-widget wall-of-charts on initial load. | Applied `#20C5E8` cyan, `#F47738` orange, `#246BCE` blue, `#9675E8` violet to `AnalyticsPanel` & `AIPredictionsView` charts. |

---

## 2. Synthesis into NEXUS COMMAND

**NEXUS COMMAND** unifies **Midnight Intelligence** (`#080D19` + `#246BCE` + `#20C5E8`), **Tactical Operations** (`#111827` + `#F47738` + `#E9AC45`), and **Graphite Intelligence** (`#1B2638` + `#243247` + `#9675E8`) into a zero-cost, offline-capable wildfire digital twin platform.
