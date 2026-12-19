/**
 * Pure numerical environmental property calculators (Three.js-independent).
 */
import type { LayerStats } from './types'

/** Base fuel weight per vegetation class (matches backend/core/config.py VEG_BASE_LOAD). */
export const VEG_FUEL_WEIGHT: ReadonlyArray<number> = [0.0, 0.2, 0.5, 0.8, 1.0, 0.3]

/** Format a stable human-readable cell code, e.g. row=5, col=12 -> "R05C12". */
export function formatCellCode(row: number, col: number): string {
  return `R${String(row).padStart(2, '0')}C${String(col).padStart(2, '0')}`
}

/**
 * Derive terrain slope (degrees) from a 64x64 elevation grid (metres)
 * using central finite differences across cell spacing `cellSizeM` (100 m),
 * with one-sided differences along grid boundaries.
 */
export function computeSlopeGridDeg(
  elevation: ArrayLike<number>,
  gridSize: number,
  cellSizeM: number,
): Float32Array {
  const out = new Float32Array(gridSize * gridSize)
  const at = (r: number, c: number) => elevation[r * gridSize + c]
  const radToDeg = 180 / Math.PI

  for (let r = 0; r < gridSize; r++) {
    for (let c = 0; c < gridSize; c++) {
      let dzdx: number
      if (c === 0) {
        dzdx = (at(r, 1) - at(r, 0)) / cellSizeM
      } else if (c === gridSize - 1) {
        dzdx = (at(r, c) - at(r, c - 1)) / cellSizeM
      } else {
        dzdx = (at(r, c + 1) - at(r, c - 1)) / (2 * cellSizeM)
      }

      let dzdy: number
      if (r === 0) {
        dzdy = (at(1, c) - at(0, c)) / cellSizeM
      } else if (r === gridSize - 1) {
        dzdy = (at(r, c) - at(r - 1, c)) / cellSizeM
      } else {
        dzdy = (at(r + 1, c) - at(r - 1, c)) / (2 * cellSizeM)
      }

      const grad = Math.hypot(dzdx, dzdy)
      out[r * gridSize + c] = Math.atan(grad) * radToDeg
    }
  }
  return out
}

/** Estimate normalized fuel load [0..1] from vegetation class and density. */
export function estimateFuelLoad(vegType: number, vegetationDensity: number): number {
  const w = VEG_FUEL_WEIGHT[vegType] ?? 0
  return Math.max(0, Math.min(1, w * Math.max(0, Math.min(1, vegetationDensity))))
}

/** Compute min, mean, max summary statistics for a numeric grid array. */
export function computeLayerStats(arr: ArrayLike<number>): LayerStats {
  const n = arr.length
  if (n === 0) return { min: 0, mean: 0, max: 0 }
  let min = Infinity
  let max = -Infinity
  let sum = 0
  for (let i = 0; i < n; i++) {
    const v = arr[i]
    if (!Number.isFinite(v)) continue
    if (v < min) min = v
    if (v > max) max = v
    sum += v
  }
  if (!Number.isFinite(min)) return { min: 0, mean: 0, max: 0 }
  return {
    min: Number(min.toFixed(2)),
    mean: Number((sum / n).toFixed(2)),
    max: Number(max.toFixed(2)),
  }
}
