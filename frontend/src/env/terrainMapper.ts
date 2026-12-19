/**
 * Pure terrain-to-grid spatial mapping helpers (Three.js-independent).
 * Single source of truth for aligning the 64x64 grid (100 m cells, 6.4x6.4 km)
 * with the horizontal world XZ plane [-31.5, +31.5].
 */

export const ENV_GRID_SIZE = 64
export const ENV_CELL_SIZE_M = 100
export const ENV_TOTAL_CELLS = ENV_GRID_SIZE * ENV_GRID_SIZE
export const ENV_HALF_EXTENT = (ENV_GRID_SIZE - 1) / 2 // 31.5

export interface CellBoundsMeters {
  northM: number
  southM: number
  westM: number
  eastM: number
  centerEastM: number
  centerSouthM: number
}

/** Convert (row, col) cell index to terrain world (x, z) coordinates. */
export function gridToWorldXZ(row: number, col: number): [number, number] {
  return [col - ENV_HALF_EXTENT, row - ENV_HALF_EXTENT]
}

/** Convert terrain world (x, z) coordinates to nearest valid (row, col) index. */
export function worldXZToGrid(worldX: number, worldZ: number): [number, number] {
  const col = Math.max(0, Math.min(ENV_GRID_SIZE - 1, Math.round(worldX + ENV_HALF_EXTENT)))
  const row = Math.max(0, Math.min(ENV_GRID_SIZE - 1, Math.round(worldZ + ENV_HALF_EXTENT)))
  return [row, col]
}

/** Compute the physical 100 m x 100 m footprint of cell (row, col) in local metres. */
export function cellBoundsMeters(row: number, col: number): CellBoundsMeters {
  const westM = col * ENV_CELL_SIZE_M
  const eastM = (col + 1) * ENV_CELL_SIZE_M
  const northM = row * ENV_CELL_SIZE_M
  const southM = (row + 1) * ENV_CELL_SIZE_M
  return {
    northM,
    southM,
    westM,
    eastM,
    centerEastM: westM + ENV_CELL_SIZE_M / 2,
    centerSouthM: northM + ENV_CELL_SIZE_M / 2,
  }
}

/** Verify bijective round-trip alignment for every cell in the 64x64 grid. */
export function checkSpatialAlignment(): boolean {
  for (let r = 0; r < ENV_GRID_SIZE; r++) {
    for (let c = 0; c < ENV_GRID_SIZE; c++) {
      const [wx, wz] = gridToWorldXZ(r, c)
      const [rr, cc] = worldXZToGrid(wx, wz)
      if (rr !== r || cc !== c) return false
    }
  }
  return true
}
