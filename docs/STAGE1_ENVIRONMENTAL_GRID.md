# FIRELINE AI — Stage 1: Environmental Data Integration

## 1. Overview

This document specifies the **64 × 64 numerical environmental grid** connected 1:1 to the existing 3D mountainous terrain and instanced virtual forest. The environmental data model is kept strictly separate from Three.js rendering components (`frontend/src/env/` on the client, `backend/core/forest.py` on the server).

## 2. Spatial Specification

| Property | Value |
|---|---|
| Grid dimensions | `64 × 64` (**4,096 cells**) |
| Cell size | `100 m × 100 m` (`1 ha = 0.01 km²`) |
| Total area | `6.4 km × 6.4 km` (**40.96 km²**) |
| 3D horizontal extent | `[-31.5, +31.5]` on X (east) and Z (south) — vertex `(row, col)` maps 1:1 to cell `(row, col)` |
| Vertical exaggeration | `2.6×` visual relief multiplier (stored `elevation` values remain in true metres) |

## 3. Cell Schema, Units, and Valid Ranges

| Field | Type | Unit | Valid Range | Source / Derivation |
|---|---|---|---|---|
| `cell_id` | `int` | ID | `0 – 4095` | `row * 64 + column` |
| `cell_code` | `string` | ID | `R00C00 – R63C63` | Formatted row/column identifier |
| `row` | `int` | index | `0 – 63` | Row index (`0` = north, `63` = south) |
| `column` | `int` | index | `0 – 63` | Column index (`0` = west, `63` = east) |
| `elevation` | `float` | `m` | `-400 – 9000` | Cleaned elevation grid (`data/clean/grid.npz`) |
| `slope` | `float` | `°` | `0 – 90` | Central finite difference over `100 m` spacing |
| `vegetation_density` | `float` | ratio | `0.0 – 1.0` | Cleaned density field (`veg_density`) |
| `vegetation_type` | `int` | class | `0 – 5` | `0` non-flammable, `1` grass, `2` shrub, `3` mixed, `4` dense, `5` settlement |
| `moisture` | `float` | `%` | `0 – 60` | Base cell moisture + atmospheric offset |
| `fuel_load` | `float` | norm | `0.0 – 1.0` | `base_fuel_weight[vegetation_type] × vegetation_density` |
| `wind_exposure` | `float` | `×` | `0.35 – 1.55` | TPI ridge exposure + windward slope alignment |
| `fire_state` | `int` | code | `0 – 3` | `0` unburned, `1` burning, `2` burned, `3` firebreak |

## 4. Calculations

1. **Slope (`propertyCalc.ts`, `forest.py`):**
   - Interior cells: $\frac{\partial z}{\partial x} = \frac{z_{r,c+1} - z_{r,c-1}}{200}$, $\frac{\partial z}{\partial y} = \frac{z_{r+1,c} - z_{r-1,c}}{200}$
   - Boundary cells: one-sided `100 m` difference
   - $\text{slope}_{\text{deg}} = \arctan\left(\sqrt{(\partial z/\partial x)^2 + (\partial z/\partial y)^2}\right) \cdot \frac{180}{\pi}$
2. **Fuel Load (`propertyCalc.ts`, `forest.py`):**
   - Weights by vegetation class: `[0.0, 0.2, 0.5, 0.8, 1.0, 0.3]`
   - $\text{fuel\_load} = \text{weight}[\text{veg\_type}] \times \text{vegetation\_density}$
   - On active/burned/cleared cells, dynamic `fuel_availability` reflects depletion.
3. **Wind Exposure (`forest.py`):**
   - Combines normalized Topographic Position Index (`tpi`) with cosine alignment between downhill terrain aspect and ambient wind-from vector, clamped to `[0.35, 1.55]`.
4. **Terrain-to-Grid Mapping (`terrainMapper.ts`):**
   - Forward: `(worldX, worldZ) = (col - 31.5, row - 31.5)`
   - Inverse: `(row, col) = (clamp(round(worldZ + 31.5), 0, 63), clamp(round(worldX + 31.5), 0, 63))`

## 5. Architecture (Decoupled Modules)

```text
frontend/src/env/
  types.ts          # EnvCell, EnvGrid, EnvLayerId, documented ranges & units
  propertyCalc.ts   # Slope finite-difference calculator, fuel load estimator, stats
  terrainMapper.ts  # Pure terrain-to-grid XZ mapping & bijective alignment check
  gridGenerator.ts  # Builds the 4,096-cell EnvGrid from backend arrays
  store.ts          # EnvGridStore (lookup + integrity/range validation)
  layers.ts         # Reusable colour ramps, units & legends for all 7 layers
  index.ts          # Public barrel export
```

Three.js components (`TerrainMesh.tsx`, `Scene3D.tsx`) consume `EnvGrid` and `sampleEnvLayerRGB()` only for rendering, keeping numerical data logic separate from 3D visuals.

## 6. Assumptions, Provenance & Limitations

- **Synthetic demonstration data:** The workspace's `data/raw/*` files are synthetic stand-ins matching the challenge format (no external official geographic dataset was present). Every inspected cell explicitly labels provenance as **`Synthetic demo data`**.
- **Vegetation-density estimate:** Derived from the cleaned cell-level `veg_density` dataset rather than photogrammetric canopy LiDAR; instanced tree counts per cell follow the same `veg_type` and `veg_density` arrays.
- **Fuel load normalization:** Stored as a unitless `[0.0, 1.0]` normalized biomass index rather than field-measured `kg/m²` until calibrated with official fuel-model tables.
- **Visual elevation exaggeration:** `2.6×` is applied solely inside the 3D vertex Y transform; numerical `elevation` and `slope` always use true metres.
