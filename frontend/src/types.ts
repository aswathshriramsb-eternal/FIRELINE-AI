export interface WeatherPoint {
  speed_ms: number
  to_deg: number
  temp_c: number
  humidity_pct: number
  moisture_offset_pct: number
}

export interface WeatherOverrides {
  wind_speed_ms: number | null
  wind_to_deg: number | null
  temp_c: number | null
  humidity_pct: number | null
  moisture_offset_pct: number
}

export interface FireUnit {
  id: number
  name: string
  kind: 'engine' | 'crew' | 'heli'
  y: number
  x: number
  speed: number
  capacity: number
  charges: number
  cooldown: number
  available: boolean
  status?: 'available' | 'assigned' | 'travelling' | 'operating' | 'unavailable'
  mode: 'fight' | 'break' | 'refill' | 'idle'
  acted: boolean
  travelling?: boolean
  target: [number, number] | null
  lat?: number
  lon?: number
  target_latlon?: [number, number]
  distance_km: number
  charges_used: number
  completed_tasks?: number
  cells_extinguished: number
  lines_cleared: number
  movement_model?: string
}

export interface ScenarioMeta {
  id: string
  name: string
  description: string
}

export interface HistoryPoint {
  step: number
  time_min: number
  burning_cells: number
  burned_cells: number
  total_affected_cells: number
  burned_ha: number
  burned_km2: number
  new_ignitions: number
  firebreak_cells: number
  assets_burned: number
  mean_intensity: number
  max_intensity: number
  contained: boolean
  contained_step: number | null
  weather: WeatherPoint
}

export interface RiskBand {
  count: number
  pct: number
}

export interface RiskDistribution {
  total_cells: number
  low: RiskBand
  moderate: RiskBand
  high: RiskBand
  critical: RiskBand
  mean: number
  max: number
}

export interface SavedRun {
  id: number
  label: string
  scenario_id: string
  strategy: string
  seed: number
  steps: number
  contained: boolean
  contained_step: number | null
  burned_ha: number
  burned_km2: number
  charges_used: number
  remaining_capacity?: number
  completed_assignments?: number
  uncontained_active_cells?: number
  travel_km: number
  assets_burned: number
  weather: WeatherPoint
  overrides: WeatherOverrides
}

export interface GeoExtra {
  dataset_id: 'nilgiris' | 'synthetic'
  is_real_dem: boolean
  meta?: {
    title?: string
    study_area?: {
      name: string
      region: string
      crs_metric: string
      crs_geo: string
      center_latlon: [number, number]
      wgs84_bounds: { west_lon: number; east_lon: number; south_lat: number; north_lat: number }
    }
    data_provenance?: Record<string, string>
    weather_meta?: {
      source?: string
      start_time_ist?: string
      end_time_ist?: string
      mean_temp_c?: number
      mean_hum_pct?: number
      mean_wind_ms?: number
    }
    land_cover_breakdown?: Record<string, number>
    elevation_range_m?: [number, number]
  }
  quality_report?: {
    status?: string
    total_cells?: number
    mean_data_confidence?: number
    crs_roundtrip_max_error_m?: number
    issues?: string[]
  }
  lat?: number[]
  lon?: number[]
  utm_e?: number[]
  utm_n?: number[]
  land_cover_code?: number[]
  data_confidence?: number[]
}

export interface StaticForestData {
  grid_size: number
  cell_size_m: number
  depot: [number, number]
  elevation: number[]
  slope: number[]
  veg_type: number[]
  vegetation_density: number[]
  asset: number[]
  dist_road_m: number[]
  ignition_risk: number[]
  vulnerability: number[]
  geo?: GeoExtra
  model_info: {
    model_label: string
    is_heuristic: boolean
    report: {
      cv?: string
      positives?: number
      cells?: number
      hgb?: { roc_auc: number; pr_auc: number; brier: number }
      logreg?: { roc_auc: number; pr_auc: number; brier: number }
      base_rate_pr_auc?: number
      feature_importance?: Record<string, number>
    }
  }
  cleaning_report: Record<string, unknown>
  scenarios: ScenarioMeta[]
}

export interface SimulationState {
  mode: 'simulation' | 'what_if'
  scenario_id: string
  strategy: 'baseline' | 'optimised' | 'assign_only'
  seed: number
  step: number
  time_min: number
  horizon_steps: number
  contained: boolean
  contained_step: number | null
  step_compute_ms: number
  weather: WeatherPoint
  overrides: WeatherOverrides
  ignitions: [number, number][]
  fire_state: number[]
  fire_intensity: number[]
  fuel_availability: number[]
  moisture: number[]
  temperature: number[]
  wind_exposure: number[]
  spread_risk: number[]
  priority_risk: number[]
  units: FireUnit[]
  metrics: {
    burned_ha: number
    burned_km2: number
    burning_cells: number
    burned_cells: number
    unburned_cells?: number
    firebreak_cells: number
    assets_burned: number
    units_deployed: number
    units_available: number
    units_assigned?: number
    units_busy?: number
    completed_assignments?: number
    charges_used: number
    charges_remaining: number
    travel_km: number
    mean_fuel_availability?: number
    mean_intensity: number
    max_intensity: number
  }
  risk_distribution: RiskDistribution
  history: HistoryPoint[]
  saved_runs: SavedRun[]
  static?: StaticForestData
}

export interface CellDetail {
  cell_id?: number
  cell_code?: string
  y: number
  x: number
  elevation: number
  slope: number
  aspect_deg: number
  tpi: number
  veg_type: number
  veg_name: string
  vegetation_density: number
  fuel_availability: number
  fuel_load?: number
  moisture: number
  temperature: number
  wind_exposure: number
  fire_state: number
  fire_state_name: string
  fire_intensity: number
  dist_road_m: number
  is_asset: boolean
  data_source?: string
  dataset_id?: string
  lat?: number
  lon?: number
  utm_e?: number
  utm_n?: number
  land_cover_code?: number
  land_cover_name?: string
  data_confidence?: number
  ignition_risk: number
  vulnerability: number
  spread_risk: number
  priority_risk: number
}

export interface CompareEpisode {
  strategy: string
  seed: number
  burned_ha: number
  burned_km2: number
  contained: boolean
  contain_steps: number
  contain_min: number
  charges_used: number
  remaining_capacity?: number
  completed_assignments?: number
  uncontained_active_cells?: number
  travel_km: number
  assets_burned: number
  firebreak_cells: number
  series_burned_km2: number[]
  series_burning: number[]
}

export interface CompareResponse {
  scenario_id: string
  seed: number
  ignitions: [number, number][]
  overrides: WeatherOverrides | null
  strategies: {
    baseline: CompareEpisode
    optimised: CompareEpisode
    assign_only: CompareEpisode
  }
  delta: {
    burned_km2_reduction_pct: number
    contain_time_reduction_pct: number
    charges_reduction_pct: number
    travel_reduction_pct: number
    assets_reduction_pct: number
  }
}

export interface BatchMetric {
  baseline: number
  baseline_sd: number
  optimised: number
  optimised_sd: number
  improvement_pct: number
  diff_ci95: [number, number]
  wilcoxon_p: number
}

export interface BatchCompareResponse {
  scenario_id: string
  seeds: number
  summary: {
    burned_km2: BatchMetric
    burned_ha: BatchMetric
    contain_steps: BatchMetric
    charges_used: BatchMetric
    travel_km: BatchMetric
    assets_burned: BatchMetric
    containment_rate: { baseline: number; optimised: number }
    win_rate_burned: number
  }
  per_seed: Array<{ seed: number; baseline: CompareEpisode; optimised: CompareEpisode }>
}

export type MapLayer =
  | 'forest'
  | 'elevation'
  | 'fuel'
  | 'moisture'
  | 'wind_exposure'
  | 'ai_risk'
  | 'spread_risk'
  | 'vulnerability'

// --- Stage 3: Predictive AI & Wildfire Risk Intelligence ---

export interface VulnerableRegion {
  region_id: string
  name: string
  asset_type: 'settlement' | 'infrastructure' | 'protected_forest' | 'road' | string
  importance: number
  centroid: [number, number]
  cell_count: number
  already_impacted_cells: number
  ignition_risk_mean: number
  forecast_exposure_max: number
  forecast_exposure_mean: number
  nearest_fire_km: number | null
  exposure_score: number
  threat_level: 'low' | 'moderate' | 'high' | 'critical'
  is_demo_asset: boolean
  explanation: string
}

export interface PredictionPayload {
  is_prediction: boolean
  disclaimer: string
  compute_ms: number
  step: number
  active_model: string
  horizon_steps: number
  horizon_min: number
  num_rollouts: number
  has_active_fire: boolean
  supported_horizons: Array<{ steps: number; label: string; description: string }>
  forecast_note: string
  ignition_risk: number[]
  ignition_excluded: number[]
  ignition_distribution: {
    eligible_cells: number
    excluded_cells: number
    low: number
    moderate: number
    high: number
    critical: number
    low_pct: number
    moderate_pct: number
    high_pct: number
    critical_pct: number
  }
  forecast_exposure: number[]
  forecast_uncertainty: number[]
  forecast_confidence: number[]
  forecast_arrival_step: number[]
  asset_mask: number[]
  vulnerable_regions: VulnerableRegion[]
  assets_note: string
}

export interface PredictionCellExplain {
  y: number
  x: number
  is_prediction: boolean
  ignition_risk: number
  ignition_category: string
  ignition_reason: string
  forecast_exposure: number
  forecast_uncertainty: number
  forecast_confidence: number
  forecast_arrival_step: number | null
  forecast_horizon_min: number
  category: string
}

export interface ModelCVMetrics {
  roc_auc: number
  pr_auc: number
  brier: number
  threshold_q75: number
  precision: number
  recall: number
  f1: number
}

export interface PredictionEvaluationReport {
  stage: string
  ignition_cv_report: {
    validation_scheme: string
    data_source: string
    ml_training_status: string
    active_model: string
    samples_flammable: number
    positives: number
    base_rate: number
    models: Record<string, ModelCVMetrics>
    feature_importance_hgb: Record<string, number>
    limitations: string[]
  }
  spread_hindcast_report: {
    scenario_id: string
    initial_step: number
    horizons: Record<string, Omit<HindcastCompareResponse, 'overlap_grid' | 'pred_prob' | 'actual_hit'>>
  }
}

export interface HindcastCompareResponse {
  horizon_steps: number
  horizon_min: number
  num_rollouts: number
  actual_new_burned_cells: number
  predicted_new_burned_cells_p50: number
  tp: number
  fp: number
  fn: number
  brier_score: number
  precision: number
  recall: number
  f1_score: number
  iou_csi: number
  arrival_mae_steps: number | null
  arrival_mae_min: number | null
  overlap_grid: number[]
  pred_prob: number[]
  actual_hit: number[]
  note: string
}

// --- Step 5: Multi-Scale Nilgiris District Explorer ---

export type ZoomScaleLevel = 'district' | 'regional' | 'local'

export interface DistrictPlace {
  name: string
  kind: string
  lat: number
  lon: number
  x_km: number
  z_km: number
  ele?: string | null
}

export interface DistrictPolyline {
  osm_id?: number | null
  kind: string
  name?: string | null
  ref?: string | null
  pts: [number, number][]
}

export interface DistrictAccommodation {
  osm_id?: number | null
  name: string
  kind: string
  lat: number
  lon: number
  x_km: number
  z_km: number
  phone?: string | null
  website?: string | null
  source?: string
}

export interface DistrictOverviewData {
  district_name: string
  osm_relation_id: number
  crs_metric: string
  crs_geo: string
  tile_resolution_m: number
  rows: number
  cols: number
  width_km: number
  height_km: number
  center_utm: [number, number]
  center_latlon: [number, number]
  utm_bounds: { west: number; east: number; south: number; north: number }
  wgs84_bounds: { west_lon: number; east_lon: number; south_lat: number; north_lat: number }
  elev_min_m: number
  elev_max_m: number
  elevation: number[]
  worldcover: number[]
  boundary_rings_km: [number, number][][]
  places: DistrictPlace[]
  roads: DistrictPolyline[]
  water: DistrictPolyline[]
  accommodations: DistrictAccommodation[]
  counts: { places: number; roads: number; water: number; accommodations: number }
}

export interface LocalBuildingsResponse {
  status: string
  buildings: Array<{ lat: number; lon: number; type: string; name?: string | null; levels?: string | null }>
  local_roads: Array<{ kind: string; name?: string | null; coords: [number, number][] }>
}
