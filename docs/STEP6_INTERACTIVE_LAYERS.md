# FIRELINE AI — Step 6: Interactive Geographical Layers

## 1. Centralized Layer Registry (`frontend/src/layers/layerRegistry.ts`)

All layers are managed through a single centralized registry (`LAYER_REGISTRY`) and immutable state map (`LayerStateMap`), avoiding ad-hoc scene mutations from individual UI buttons.

Each entry specifies:
- `id` (unique layer ID), `name`, `category` (`terrain | environmental | infrastructure | accommodation | fireline`)
- `dataSource`, `available` (`boolean`), `unavailableReason` (when missing)
- `defaultVisible`, `supportsOpacity`, `defaultOpacity`, and structured `legend` (`categorical` swatches or `continuous` colour ramp)

## 2. Implemented vs Unavailable Layers (Honest Dataset Audit)

| Category | Implemented (Real Data / Live Sim) | Unavailable (Marked `N/A`, Not Fabricated) |
|---|---|---|
| **A. Terrain** | 3D Terrain, Elevation Colour Map (`27–2,555 m`), Slope (`0–40°+`), Hillshade | — |
| **B. Environmental** | Forest Cover, Vegetation Classification, Tree Density, Grassland (`30`), Agricultural Land (`40`), Water Bodies & Rivers (`80` + OSM waterways) | **Plantation** (not separated as a distinct class in ESA WorldCover 2021) |
| **C. Infrastructure** | National Highways (`trunk`), State Highways (`primary/secondary`), Local Roads (`tertiary` + Local LOD), Buildings (Local LOD), Towns & Settlements | **Public Infrastructure** (no district-wide utility/hospital shapefile imported) |
| **D. Accommodation** | Hotels (`225`), Guest Houses (`46`), Homestays / Hostels (`26`), Chalets / Cottages (`8`) | **Resorts** (`0` OSM records), **Lodges** (`0` OSM records) |
| **E. Fireline AI** | Active Fire & Intensity, Burned Area Scar, Fire-Risk Zones (with opacity), Predicted Fire Spread (with opacity), Firefighting Units, Vulnerable Assets, Resource Deployment Vectors | — |

## 3. Interactive Components

- **`LayerControlPanel.tsx`**: 5-category accordion, individual & category-level (`All / None`) toggles, `Show All / Minimal / Reset` bulk buttons, opacity sliders for Risk & Spread overlays, and live feature search (towns, peaks, accommodations).
- **`DynamicLegend.tsx`**: Renders legends dynamically only for currently visible layers.
- **`CellInspector.tsx`**: Displays real dataset attributes for Terrain/Fire cells, Buildings, Accommodations (including real OSM phone & website when present), Roads, and Places, with `Focus` navigation and `Clear` controls.
