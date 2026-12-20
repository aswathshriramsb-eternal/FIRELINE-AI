# FIRELINE AI — Information Architecture (`INFORMATION_ARCHITECTURE.md`)

## Primary Navigation (9 Top-Level Routes)

| Route | Component | Primary Purpose | Layout Pattern |
|---|---|---|---|
| **Overview** | [OverviewView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/OverviewView.tsx) | Mission Command entry & status summary | Header + `NexusMetricStrip` + Asymmetric 2/3 Asset Table & 1/3 Fleet/Directory |
| **Simulation Twin** | [App.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/App.tsx) (`Scene3D`, `ForestCanvas`) | Interactive 64×64 (100 m) wildfire spread & containment twin | Collapsible Left Overlays + Large 3D/2D Canvas + Right Inspector/Fleet + Bottom Command Bar |
| **Nilgiris Twin** | [DistrictExplorer3D.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/twin3d/DistrictExplorer3D.tsx), [GeographicControls.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/GeographicControls.tsx) | Multi-scale 85.5 × 58 km Nilgiris district terrain & study-area selector | Full-height 3D District Canvas + Searchable Layer & Navigation Panel |
| **AI Intelligence** | [AIIntelligenceHub.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/AIIntelligenceHub.tsx) | Unified console for Models 01–07, 09, 12 (`Ignition & Spread`, `Fuel & Terrain`, `Resource Dispatch`, `Smoke, Routes & Recovery`) | Sub-module Switcher + Task-specific Analytical Layouts |
| **Incidents** | [IncidentsView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/IncidentsView.tsx), [DualNotificationConsole.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/DualNotificationConsole.tsx) | Model 08 incident verification + System A Ops & System B Community approval | Sub-tabs + Sortable Incident Table + Right Inspector / Geo-Approval Gate |
| **Analytics** | [AnalyticsPanel.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/AnalyticsPanel.tsx) | Time-series progression, risk histogram, fleet telemetry, CSV/JSON export | `NexusMetricStrip` + 3-Chart Row + Fleet Table & Model Transparency |
| **Compare** | [CompareView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/CompareView.tsx) | Deterministic single-seed & multi-seed Wilcoxon comparison | Controls Header + Delta Strip + Grouped & Time-Series Charts + Breakdown Tables |
| **System & Models** | [SystemHealthView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/SystemHealthView.tsx) | Live health checks, inference probes & honest limitations (Models 01–12) | Status Strip + Structured 12-Model Audit Matrix |
| **Data & Docs** | [DataSourcesView.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/DataSourcesView.tsx) | Dataset provenance, live FIRMS status, architecture, user guide, glossary | Tabbed Reference Workspace + Dataset Inventory Table |

## Global Navigation Mechanisms
- **Collapsible Desktop Sidebar** (`w-48` ↔ `w-14`) + **Horizontal Mobile Pill Switcher** (`< lg`).
- **`Ctrl+K` Command Palette** ([CommandPalette.tsx](file:///d:/OneDrive/Documents/fireline/frontend/src/components/CommandPalette.tsx)) with direct jumps to all 9 routes, all 4 AI Intelligence sub-modules, simulation playback controls, and dataset switching.
