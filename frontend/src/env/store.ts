/**
 * In-memory Environmental Grid Store with lookup, slicing, and integrity validation.
 */
import { computeLayerStats } from './propertyCalc'
import { checkSpatialAlignment, ENV_GRID_SIZE, ENV_TOTAL_CELLS } from './terrainMapper'
import {
  ENV_VALID_RANGES,
  type EnvCell,
  type EnvGrid,
  type EnvValidationReport,
  type ValidationIssue,
} from './types'

export class EnvGridStore {
  readonly grid: EnvGrid

  constructor(grid: EnvGrid) {
    this.grid = grid
  }

  getCell(row: number, col: number): EnvCell | null {
    const n = this.grid.meta.gridSize
    if (row < 0 || row >= n || col < 0 || col >= n) return null
    return this.grid.cells[row * n + col] ?? null
  }

  getCellById(cellId: number): EnvCell | null {
    return this.grid.cells[cellId] ?? null
  }

  /** Validate all 4,096 cells, ID uniqueness, terrain alignment, and documented numeric ranges. */
  validate(): EnvValidationReport {
    const issues: ValidationIssue[] = []
    const seenIds = new Set<number>()
    let duplicateIds = 0
    let missingCells = 0
    let invalidNumberCount = 0
    let outOfRangeCount = 0

    for (let i = 0; i < ENV_TOTAL_CELLS; i++) {
      const cell = this.grid.cells[i]
      if (!cell) {
        missingCells++
        issues.push({ cell_id: i, field: 'cell', message: 'Missing grid cell' })
        continue
      }
      if (seenIds.has(cell.cell_id)) {
        duplicateIds++
        issues.push({ cell_id: cell.cell_id, field: 'cell_id', message: 'Duplicate cell_id' })
      }
      seenIds.add(cell.cell_id)

      const checks: Array<[keyof typeof ENV_VALID_RANGES, number]> = [
        ['elevation', cell.elevation],
        ['slope', cell.slope],
        ['vegetation_density', cell.vegetation_density],
        ['vegetation_type', cell.vegetation_type],
        ['moisture', cell.moisture],
        ['fuel_load', cell.fuel_load],
        ['wind_exposure', cell.wind_exposure],
        ['fire_state', cell.fire_state],
      ]

      for (const [field, value] of checks) {
        if (!Number.isFinite(value)) {
          invalidNumberCount++
          if (issues.length < 25) {
            issues.push({ cell_id: cell.cell_id, field, message: `Invalid number: ${String(value)}` })
          }
          continue
        }
        const b = ENV_VALID_RANGES[field]
        if (value < b.min || value > b.max) {
          outOfRangeCount++
          if (issues.length < 25) {
            issues.push({
              cell_id: cell.cell_id,
              field,
              message: `${value} outside valid range [${b.min}, ${b.max}] ${b.unit}`,
            })
          }
        }
      }
    }

    const alignmentOk =
      this.grid.meta.gridSize === ENV_GRID_SIZE && checkSpatialAlignment()

    const valid =
      this.grid.cells.length === ENV_TOTAL_CELLS &&
      missingCells === 0 &&
      duplicateIds === 0 &&
      invalidNumberCount === 0 &&
      outOfRangeCount === 0 &&
      alignmentOk

    return {
      valid,
      cellCount: this.grid.cells.length,
      expectedCells: ENV_TOTAL_CELLS,
      missingCells,
      duplicateIds,
      outOfRangeCount,
      invalidNumberCount,
      alignmentOk,
      issues,
      stats: {
        elevation: computeLayerStats(this.grid.arrays.elevation),
        slope: computeLayerStats(this.grid.arrays.slope),
        vegetation_density: computeLayerStats(this.grid.arrays.vegetation_density),
        moisture: computeLayerStats(this.grid.arrays.moisture),
        fuel_load: computeLayerStats(this.grid.arrays.fuel_load),
        wind_exposure: computeLayerStats(this.grid.arrays.wind_exposure),
      },
    }
  }
}
