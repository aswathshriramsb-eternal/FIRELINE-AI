/**
 * Reusable Environmental Visualisation Layer Registry & Colour Ramps.
 * Decouples layer definitions, units, legends, and colour mappings from Three.js meshes.
 */
import type { EnvGrid, EnvLayerId } from './types'

export interface EnvLayerSpec {
  id: EnvLayerId
  label: string
  shortLabel: string
  unit: string
  domain: [number, number]
  /** CSS linear-gradient string for the HUD colourbar legend */
  gradientCss: string
  description: string
  sampleRGB: (value: number) => [number, number, number]
}

function lerpRGB(
  v: number,
  lo: number,
  hi: number,
  stops: Array<[number, [number, number, number]]>,
): [number, number, number] {
  const t = hi <= lo ? 0 : Math.max(0, Math.min(1, (v - lo) / (hi - lo)))
  for (let i = 0; i < stops.length - 1; i++) {
    const [t0, c0] = stops[i]
    const [t1, c1] = stops[i + 1]
    if (t >= t0 && t <= t1) {
      const k = t1 <= t0 ? 0 : (t - t0) / (t1 - t0)
      return [
        c0[0] + (c1[0] - c0[0]) * k,
        c0[1] + (c1[1] - c0[1]) * k,
        c0[2] + (c1[2] - c0[2]) * k,
      ]
    }
  }
  return stops[stops.length - 1][1]
}

export const ENV_LAYERS: Record<EnvLayerId, EnvLayerSpec> = {
  terrain: {
    id: 'terrain',
    label: 'Forest Terrain',
    shortLabel: 'Terrain',
    unit: 'biome',
    domain: [0, 1],
    gradientCss: 'linear-gradient(90deg, #2b4a33, #5f7a44, #9c8f62)',
    description: 'Natural biome and altitude-graded terrain surface.',
    sampleRGB: () => [0.2, 0.35, 0.2],
  },
  elevation: {
    id: 'elevation',
    label: 'Elevation',
    shortLabel: 'Elevation',
    unit: 'm',
    domain: [700, 1125],
    gradientCss: 'linear-gradient(90deg, #1d4e3e, #4d8a55, #c8b86d, #d8cfc0)',
    description: 'Altitude above mean sea level mapped from the 64×64 terrain mesh.',
    sampleRGB: (v) =>
      lerpRGB(v, 700, 1125, [
        [0.0, [0.11, 0.31, 0.24]],
        [0.35, [0.30, 0.54, 0.33]],
        [0.72, [0.78, 0.72, 0.43]],
        [1.0, [0.88, 0.84, 0.78]],
      ]),
  },
  slope: {
    id: 'slope',
    label: 'Slope',
    shortLabel: 'Slope',
    unit: '°',
    domain: [0, 16],
    gradientCss: 'linear-gradient(90deg, #1e3a5f, #2e8b57, #eab308, #dc2626)',
    description: 'Terrain steepness computed via central finite differences (100 m spacing).',
    sampleRGB: (v) =>
      lerpRGB(v, 0, 16, [
        [0.0, [0.12, 0.23, 0.37]],
        [0.35, [0.18, 0.55, 0.34]],
        [0.7, [0.92, 0.70, 0.03]],
        [1.0, [0.86, 0.15, 0.15]],
      ]),
  },
  vegetation_density: {
    id: 'vegetation_density',
    label: 'Vegetation Density',
    shortLabel: 'Veg. Density',
    unit: '0–1',
    domain: [0, 1],
    gradientCss: 'linear-gradient(90deg, #27272a, #4d7c0f, #15803d, #052e16)',
    description: 'Canopy/biomass density per 100 m × 100 m cell.',
    sampleRGB: (v) =>
      lerpRGB(v, 0, 1, [
        [0.0, [0.22, 0.22, 0.24]],
        [0.35, [0.36, 0.54, 0.16]],
        [0.7, [0.14, 0.52, 0.24]],
        [1.0, [0.06, 0.26, 0.12]],
      ]),
  },
  moisture: {
    id: 'moisture',
    label: 'Moisture',
    shortLabel: 'Moisture',
    unit: '%',
    domain: [5, 30],
    gradientCss: 'linear-gradient(90deg, #9a4a1e, #c89d54, #2b8fa3, #0e4f7a)',
    description: 'Fuel moisture content (%) adjusted by active atmospheric offset.',
    sampleRGB: (v) =>
      lerpRGB(v, 5, 30, [
        [0.0, [0.62, 0.30, 0.12]],
        [0.35, [0.78, 0.62, 0.33]],
        [0.7, [0.17, 0.56, 0.64]],
        [1.0, [0.06, 0.31, 0.48]],
      ]),
  },
  fuel_load: {
    id: 'fuel_load',
    label: 'Fuel Load',
    shortLabel: 'Fuel Load',
    unit: '0–1',
    domain: [0, 1],
    gradientCss: 'linear-gradient(90deg, #1a2422, #5c6b2e, #d99b26, #c2410c)',
    description: 'Normalized combustible biomass load (vegetation class × density).',
    sampleRGB: (v) =>
      lerpRGB(v, 0, 1, [
        [0.0, [0.10, 0.14, 0.13]],
        [0.35, [0.36, 0.42, 0.18]],
        [0.72, [0.85, 0.61, 0.15]],
        [1.0, [0.76, 0.25, 0.05]],
      ]),
  },
  wind_exposure: {
    id: 'wind_exposure',
    label: 'Wind Exposure',
    shortLabel: 'Wind Exp.',
    unit: '×',
    domain: [0.55, 1.4],
    gradientCss: 'linear-gradient(90deg, #1f3f7a, #475569, #e56126)',
    description: 'Topographic ridge/aspect wind exposure factor.',
    sampleRGB: (v) =>
      lerpRGB(v, 0.55, 1.4, [
        [0.0, [0.12, 0.25, 0.48]],
        [0.5, [0.30, 0.36, 0.44]],
        [1.0, [0.90, 0.38, 0.15]],
      ]),
  },
}

export const ENV_LAYER_ORDER: EnvLayerId[] = [
  'terrain',
  'elevation',
  'slope',
  'vegetation_density',
  'moisture',
  'fuel_load',
  'wind_exposure',
]

/** Compute dynamic display domain for a layer so both Nilgiris (1807–2627 m) and Synthetic (704–1120 m) scale accurately. */
export function getEnvLayerDomain(grid: EnvGrid, layerId: EnvLayerId): [number, number] {
  const spec = ENV_LAYERS[layerId]
  if (layerId === 'elevation' || layerId === 'slope') {
    const arr = layerId === 'elevation' ? grid.arrays.elevation : grid.arrays.slope
    let lo = Infinity
    let hi = -Infinity
    for (let i = 0; i < arr.length; i++) {
      if (arr[i] < lo) lo = arr[i]
      if (arr[i] > hi) hi = arr[i]
    }
    if (Number.isFinite(lo) && hi > lo) {
      return layerId === 'elevation' ? [Math.floor(lo), Math.ceil(hi)] : [0, Math.ceil(hi)]
    }
  }
  return spec.domain
}

/** Sample the normalized [0..1] RGB triple for cell index `i` under layer `layerId`. */
export function sampleEnvLayerRGB(
  grid: EnvGrid,
  layerId: EnvLayerId,
  cellIndex: number,
): [number, number, number] {
  const spec = ENV_LAYERS[layerId]
  if (layerId === 'elevation') {
    const [lo, hi] = getEnvLayerDomain(grid, 'elevation')
    const t = hi <= lo ? 0 : (grid.arrays.elevation[cellIndex] - lo) / (hi - lo)
    return spec.sampleRGB(700 + t * (1125 - 700))
  }
  if (layerId === 'slope') {
    const [lo, hi] = getEnvLayerDomain(grid, 'slope')
    const t = hi <= lo ? 0 : (grid.arrays.slope[cellIndex] - lo) / (hi - lo)
    return spec.sampleRGB(t * 16)
  }
  switch (layerId) {
    case 'vegetation_density':
      return spec.sampleRGB(grid.arrays.vegetation_density[cellIndex])
    case 'moisture':
      return spec.sampleRGB(grid.arrays.moisture[cellIndex])
    case 'fuel_load':
      return spec.sampleRGB(grid.arrays.fuel_load[cellIndex])
    case 'wind_exposure':
      return spec.sampleRGB(grid.arrays.wind_exposure[cellIndex])
    default:
      return spec.sampleRGB(0)
  }
}
