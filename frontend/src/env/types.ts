/**
 * Stage 1: Environmental Data Model Types, Units, and Valid Ranges.
 * Kept strictly independent from Three.js rendering components.
 */

export type EnvLayerId =
  | 'terrain'
  | 'elevation'
  | 'slope'
  | 'vegetation_density'
  | 'moisture'
  | 'fuel_load'
  | 'wind_exposure'

export type DataSourceKind = 'synthetic-demo' | 'official-dataset'

export interface EnvCell {
  /** Zero-based unique sequential identifier (0..4095) */
  cell_id: number
  /** Human-readable coordinate code, e.g. "R00C00" */
  cell_code: string
  /** Grid row (0 = north, 63 = south) */
  row: number
  /** Grid column (0 = west, 63 = east) */
  column: number
  /** Elevation above mean sea level, metres (m) */
  elevation: number
  /** Terrain slope magnitude computed from elevation differences, degrees (°) */
  slope: number
  /** Normalized canopy/biomass density [0.0, 1.0] (unitless) */
  vegetation_density: number
  /** Vegetation class ID (0=non-flammable, 1=grass, 2=shrub, 3=mixed, 4=dense, 5=settlement) */
  vegetation_type: number
  /** Human-readable vegetation class name */
  vegetation_type_name: string
  /** Fine fuel moisture content, percent (%) */
  moisture: number
  /** Available fuel load normalized [0.0, 1.0] (unitless proxy derived from veg type × density) */
  fuel_load: number
  /** Terrain/aspect wind exposure multiplier [0.35, 1.55] (unitless) */
  wind_exposure: number
  /** Fire state code (0=unburned, 1=burning, 2=burned, 3=firebreak) */
  fire_state: number
  /** Human-readable fire state name */
  fire_state_name: string
}

export interface RangeBound {
  min: number
  max: number
  unit: string
  label: string
}

export const ENV_VALID_RANGES: Record<
  'elevation' | 'slope' | 'vegetation_density' | 'vegetation_type' | 'moisture' | 'fuel_load' | 'wind_exposure' | 'fire_state',
  RangeBound
> = {
  elevation: { min: -400, max: 9000, unit: 'm', label: 'Elevation' },
  slope: { min: 0, max: 90, unit: '°', label: 'Slope' },
  vegetation_density: { min: 0, max: 1, unit: 'ratio', label: 'Vegetation Density' },
  vegetation_type: { min: 0, max: 5, unit: 'class', label: 'Vegetation Class' },
  moisture: { min: 0, max: 60, unit: '%', label: 'Moisture' },
  fuel_load: { min: 0, max: 1, unit: 'norm', label: 'Fuel Load' },
  wind_exposure: { min: 0.35, max: 1.55, unit: '×', label: 'Wind Exposure' },
  fire_state: { min: 0, max: 3, unit: 'state', label: 'Fire State' },
}

export const VEG_TYPE_LABELS: Record<number, string> = {
  0: 'Non-flammable / Water / Rock',
  1: 'Grassland',
  2: 'Shrubland',
  3: 'Mixed Forest',
  4: 'Dense Forest',
  5: 'Settlement / Asset',
}

export const FIRE_STATE_LABELS: Record<number, string> = {
  0: 'unburned',
  1: 'burning',
  2: 'burned',
  3: 'firebreak',
}

export interface EnvGridMetadata {
  gridSize: number
  totalCells: number
  cellSizeM: number
  areaKm: [number, number]
  areaKm2: number
  dataSource: DataSourceKind
  dataSourceNote: string
}

export interface EnvGrid {
  meta: EnvGridMetadata
  cells: EnvCell[]
  /** Dense typed arrays aligned row-major (length 4,096) for fast GPU/canvas layer mapping */
  arrays: {
    elevation: Float32Array
    slope: Float32Array
    vegetation_density: Float32Array
    vegetation_type: Int8Array
    moisture: Float32Array
    fuel_load: Float32Array
    wind_exposure: Float32Array
    fire_state: Int8Array
  }
}

export interface LayerStats {
  min: number
  mean: number
  max: number
}

export interface ValidationIssue {
  cell_id?: number
  field: string
  message: string
}

export interface EnvValidationReport {
  valid: boolean
  cellCount: number
  expectedCells: number
  missingCells: number
  duplicateIds: number
  outOfRangeCount: number
  invalidNumberCount: number
  alignmentOk: boolean
  issues: ValidationIssue[]
  stats: Record<'elevation' | 'slope' | 'vegetation_density' | 'moisture' | 'fuel_load' | 'wind_exposure', LayerStats>
}
