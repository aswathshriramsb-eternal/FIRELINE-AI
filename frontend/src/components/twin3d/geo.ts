/** Shared 64x64 dataset <-> 3D Three.js world coordinate helpers. */
export const GRID_N = 64
export const HALF = (GRID_N - 1) / 2 // 31.5 -> 64 vertices span [-31.5, +31.5]
export const ELEV_EXAGGERATION = 1.55 // natural mountain relief proportion (fits Nilgiris 820m & Synthetic 416m cleanly)

export function getMinMaxElev(elev: number[]): { min: number; max: number } {
  let min = Infinity
  let max = -Infinity
  for (let i = 0; i < elev.length; i++) {
    const v = elev[i]
    if (v < min) min = v
    if (v > max) max = v
  }
  return { min, max }
}

/** Convert actual elevation in metres to 3D Y height in world units. */
export function elevToY(elevM: number, minElev: number): number {
  return ((elevM - minElev) / 100) * ELEV_EXAGGERATION
}

/** Grid cell (row=y, col=x) to world X, Z coordinates. */
export function cellToXZ(row: number, col: number): [number, number] {
  return [col - HALF, row - HALF]
}

/** World X, Z coordinates back to nearest valid grid cell (row=y, col=x). */
export function worldToCell(wx: number, wz: number): [number, number] {
  const col = Math.max(0, Math.min(GRID_N - 1, Math.round(wx + HALF)))
  const row = Math.max(0, Math.min(GRID_N - 1, Math.round(wz + HALF)))
  return [row, col]
}

/** Bilinearly sample terrain height at continuous (row, col) coordinates so trees & units sit flush. */
export function sampleHeight(elev: number[], minElev: number, row: number, col: number): number {
  const r = Math.max(0, Math.min(GRID_N - 1.0001, row))
  const c = Math.max(0, Math.min(GRID_N - 1.0001, col))
  const r0 = Math.floor(r)
  const c0 = Math.floor(c)
  const r1 = Math.min(GRID_N - 1, r0 + 1)
  const c1 = Math.min(GRID_N - 1, c0 + 1)
  const fr = r - r0
  const fc = c - c0

  const h00 = elevToY(elev[r0 * GRID_N + c0], minElev)
  const h01 = elevToY(elev[r0 * GRID_N + c1], minElev)
  const h10 = elevToY(elev[r1 * GRID_N + c0], minElev)
  const h11 = elevToY(elev[r1 * GRID_N + c1], minElev)

  const hx0 = h00 * (1 - fc) + h01 * fc
  const hx1 = h10 * (1 - fc) + h11 * fc
  return hx0 * (1 - fr) + hx1 * fr
}

/** Deterministic PRNG (Mulberry32) so tree placement is identical every render. */
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0
  return () => {
    a |= 0
    a = (a + 0x6d2b79f5) | 0
    let t = Math.imul(a ^ (a >>> 15), 1 | a)
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296
  }
}

/** Altitude-based natural mountain terrain RGB (0..1 linear-friendly). */
export function altitudeRGB(t: number): [number, number, number] {
  const c = Math.max(0, Math.min(1, t))
  if (c < 0.25) {
    const k = c / 0.25
    return [0.18 + 0.08 * k, 0.28 + 0.09 * k, 0.17 + 0.04 * k] // lush valley
  }
  if (c < 0.6) {
    const k = (c - 0.25) / 0.35
    return [0.26 + 0.10 * k, 0.37 + 0.03 * k, 0.21 + 0.02 * k] // montane slopes
  }
  if (c < 0.85) {
    const k = (c - 0.6) / 0.25
    return [0.36 + 0.14 * k, 0.40 + 0.04 * k, 0.23 + 0.08 * k] // highland ridge
  }
  const k = (c - 0.85) / 0.15
  return [0.50 + 0.14 * k, 0.44 + 0.15 * k, 0.31 + 0.18 * k] // exposed alpine rock
}
