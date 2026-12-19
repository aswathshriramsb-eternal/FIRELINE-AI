/**
 * Stage 1 Environmental Grid Generator.
 * Converts static terrain + current environmental arrays into a validated 64x64 EnvGrid.
 * Clearly labels data provenance as synthetic demonstration data when using data/raw stand-ins.
 */
import type { SimulationState, StaticForestData } from '../types'
import { computeSlopeGridDeg, estimateFuelLoad, formatCellCode } from './propertyCalc'
import { ENV_CELL_SIZE_M, ENV_GRID_SIZE, ENV_TOTAL_CELLS } from './terrainMapper'
import {
  FIRE_STATE_LABELS,
  VEG_TYPE_LABELS,
  type EnvCell,
  type EnvGrid,
} from './types'

export function buildEnvGrid(staticData: StaticForestData, simState: SimulationState): EnvGrid {
  const n = staticData.grid_size || ENV_GRID_SIZE
  const cellSizeM = staticData.cell_size_m || ENV_CELL_SIZE_M
  const total = n * n

  const elevation = Float32Array.from(staticData.elevation)
  // Derive slope directly from the terrain elevation grid using central finite differences
  const slope = computeSlopeGridDeg(elevation, n, cellSizeM)
  const vegetation_density = Float32Array.from(staticData.vegetation_density)
  const vegetation_type = Int8Array.from(staticData.veg_type)
  const moisture = Float32Array.from(simState.moisture)
  const wind_exposure = Float32Array.from(simState.wind_exposure)
  const fire_state = Int8Array.from(simState.fire_state)

  // Use dynamic fuel availability when present, falling back to estimated class × density
  const fuel_load = new Float32Array(total)
  const cells: EnvCell[] = new Array(total)

  for (let row = 0; row < n; row++) {
    for (let col = 0; col < n; col++) {
      const i = row * n + col
      const vt = vegetation_type[i]
      const fs = fire_state[i]
      const fl =
        simState.fuel_availability && Number.isFinite(simState.fuel_availability[i])
          ? simState.fuel_availability[i]
          : estimateFuelLoad(vt, vegetation_density[i])
      fuel_load[i] = fl

      cells[i] = {
        cell_id: i,
        cell_code: formatCellCode(row, col),
        row,
        column: col,
        elevation: Number(elevation[i].toFixed(2)),
        slope: Number(slope[i].toFixed(2)),
        vegetation_density: Number(vegetation_density[i].toFixed(3)),
        vegetation_type: vt,
        vegetation_type_name: VEG_TYPE_LABELS[vt] ?? 'Unknown',
        moisture: Number(moisture[i].toFixed(2)),
        fuel_load: Number(fl.toFixed(3)),
        wind_exposure: Number(wind_exposure[i].toFixed(3)),
        fire_state: fs,
        fire_state_name: FIRE_STATE_LABELS[fs] ?? 'unburned',
      }
    }
  }

  return {
    meta: {
      gridSize: n,
      totalCells: ENV_TOTAL_CELLS,
      cellSizeM,
      areaKm: [Number(((n * cellSizeM) / 1000).toFixed(2)), Number(((n * cellSizeM) / 1000).toFixed(2))],
      areaKm2: Number(((total * cellSizeM * cellSizeM) / 1_000_000).toFixed(2)),
      dataSource: 'synthetic-demo',
      dataSourceNote: 'Synthetic demonstration dataset (replace data/raw/* with official files when supplied).',
    },
    cells,
    arrays: {
      elevation,
      slope,
      vegetation_density,
      vegetation_type,
      moisture,
      fuel_load,
      wind_exposure,
      fire_state,
    },
  }
}
