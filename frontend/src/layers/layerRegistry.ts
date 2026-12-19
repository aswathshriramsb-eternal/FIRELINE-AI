/**
 * Centralized Layer Registry & Visibility/Opacity State Manager (Step 6).
 * Strictly exposes only layers backed by real datasets or live simulation outputs,
 * while explicitly marking missing datasets as unavailable.
 */

export type LayerCategory =
  | 'terrain'
  | 'environmental'
  | 'infrastructure'
  | 'accommodation'
  | 'fireline'

export type LayerId =
  // A. Terrain
  | 'terrain_3d'
  | 'terrain_elevation'
  | 'terrain_slope'
  | 'terrain_hillshade'
  // B. Environmental
  | 'env_forest'
  | 'env_veg_class'
  | 'env_tree_density'
  | 'env_grassland'
  | 'env_agricultural'
  | 'env_water'
  | 'env_plantation'
  // C. Infrastructure
  | 'infra_national_hw'
  | 'infra_state_hw'
  | 'infra_local_roads'
  | 'infra_buildings'
  | 'infra_settlements'
  | 'infra_public'
  // D. Accommodation
  | 'accom_hotels'
  | 'accom_guest_houses'
  | 'accom_homestays'
  | 'accom_chalets'
  | 'accom_resorts'
  | 'accom_lodges'
  // E. Fireline AI
  | 'fire_active'
  | 'fire_burned'
  | 'fire_risk'
  | 'fire_spread'
  | 'fire_units'
  | 'fire_assets'
  | 'fire_deployment'

export interface LayerLegendSwatch {
  color: string
  label: string
}

export interface LayerLegend {
  title: string
  type: 'categorical' | 'continuous'
  swatches?: LayerLegendSwatch[]
  gradientCss?: string
  minLabel?: string
  maxLabel?: string
}

export interface LayerDefinition {
  id: LayerId
  name: string
  category: LayerCategory
  dataSource: string
  available: boolean
  unavailableReason?: string
  defaultVisible: boolean
  supportsOpacity?: boolean
  defaultOpacity: number
  legend?: LayerLegend
}

export interface LayerRuntimeEntry {
  visible: boolean
  opacity: number
  loading?: boolean
}

export type LayerStateMap = Record<LayerId, LayerRuntimeEntry>

export const CATEGORY_LABELS: Record<LayerCategory, string> = {
  terrain: 'A. Terrain Layers',
  environmental: 'B. Environmental Layers',
  infrastructure: 'C. Infrastructure Layers',
  accommodation: 'D. Accommodation Layers',
  fireline: 'E. Fireline AI Layers',
}

export const LAYER_REGISTRY: LayerDefinition[] = [
  // --- A. TERRAIN ---
  {
    id: 'terrain_3d',
    name: '3D Terrain',
    category: 'terrain',
    dataSource: 'Copernicus DEM GLO-30 (30 m)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: '3D Terrain Surface',
      type: 'categorical',
      swatches: [
        { color: '#2b4a33', label: 'Valley / Forest' },
        { color: '#6b7044', label: 'Montane Slope' },
        { color: '#9c8f62', label: 'Highland Ridge' },
      ],
    },
  },
  {
    id: 'terrain_elevation',
    name: 'Elevation Colour Map',
    category: 'terrain',
    dataSource: 'Copernicus DEM GLO-30 (EPSG:32643)',
    available: true,
    defaultVisible: false,
    defaultOpacity: 1,
    legend: {
      title: 'Elevation (m ASL)',
      type: 'continuous',
      gradientCss: 'linear-gradient(90deg, #1d4e3e, #4d8a55, #c8b86d, #e0d7c8)',
      minLabel: 'Low (27 m)',
      maxLabel: 'High (2,555 m)',
    },
  },
  {
    id: 'terrain_slope',
    name: 'Slope',
    category: 'terrain',
    dataSource: 'Derived from Copernicus DEM',
    available: true,
    defaultVisible: false,
    defaultOpacity: 1,
    legend: {
      title: 'Terrain Slope (°)',
      type: 'continuous',
      gradientCss: 'linear-gradient(90deg, #1e3a5f, #2e8b57, #eab308, #dc2626)',
      minLabel: '0° Flat',
      maxLabel: '40°+ Steep',
    },
  },
  {
    id: 'terrain_hillshade',
    name: 'Hillshade',
    category: 'terrain',
    dataSource: 'DEM Vertex Normals & Sun Shading',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },

  // --- B. ENVIRONMENTAL ---
  {
    id: 'env_forest',
    name: 'Forest Cover (3D Trees)',
    category: 'environmental',
    dataSource: 'ESA WorldCover 2021 (10 m)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: 'Forest Cover',
      type: 'categorical',
      swatches: [
        { color: '#1b4b26', label: 'Dense Forest (Tree cover ≥60%)' },
        { color: '#2b6a38', label: 'Open / Mixed Forest' },
      ],
    },
  },
  {
    id: 'env_veg_class',
    name: 'Vegetation Classification',
    category: 'environmental',
    dataSource: 'ESA WorldCover 2021 v200',
    available: true,
    defaultVisible: false,
    defaultOpacity: 1,
    legend: {
      title: 'Land-Cover Classification',
      type: 'categorical',
      swatches: [
        { color: '#1d4a26', label: 'Tree Cover (10)' },
        { color: '#426630', label: 'Shrubland (20)' },
        { color: '#667d3b', label: 'Grassland (30)' },
        { color: '#788038', label: 'Cropland / Ag (40)' },
        { color: '#1e4f7a', label: 'Water (80)' },
      ],
    },
  },
  {
    id: 'env_tree_density',
    name: 'Tree Density',
    category: 'environmental',
    dataSource: 'ESA WorldCover Fractional Cover',
    available: true,
    defaultVisible: false,
    defaultOpacity: 1,
    legend: {
      title: 'Vegetation Density (0–1)',
      type: 'continuous',
      gradientCss: 'linear-gradient(90deg, #27272a, #4d7c0f, #15803d, #052e16)',
      minLabel: '0.0 Sparse',
      maxLabel: '1.0 Dense',
    },
  },
  {
    id: 'env_grassland',
    name: 'Grassland',
    category: 'environmental',
    dataSource: 'ESA WorldCover Class 30',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'env_agricultural',
    name: 'Agricultural Land',
    category: 'environmental',
    dataSource: 'ESA WorldCover Class 40',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'env_water',
    name: 'Water Bodies & Rivers',
    category: 'environmental',
    dataSource: 'OSM Waterways + WorldCover Class 80',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: 'Hydrology',
      type: 'categorical',
      swatches: [{ color: '#38bdf8', label: 'Rivers, Streams & Reservoirs' }],
    },
  },
  {
    id: 'env_plantation',
    name: 'Plantation (Tea / Timber)',
    category: 'environmental',
    dataSource: 'Unavailable',
    available: false,
    unavailableReason: 'Not separated as a distinct class in ESA WorldCover 2021',
    defaultVisible: false,
    defaultOpacity: 1,
  },

  // --- C. INFRASTRUCTURE ---
  {
    id: 'infra_national_hw',
    name: 'National Highways (Trunk)',
    category: 'infrastructure',
    dataSource: 'OpenStreetMap (highway=trunk)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: 'Road Network',
      type: 'categorical',
      swatches: [
        { color: '#f59e0b', label: 'National Highway (Trunk)' },
        { color: '#cbd5e1', label: 'State Highway (Primary/Secondary)' },
        { color: '#94a3b8', label: 'Local Road (Tertiary/Residential)' },
      ],
    },
  },
  {
    id: 'infra_state_hw',
    name: 'State Highways (Primary/Sec)',
    category: 'infrastructure',
    dataSource: 'OpenStreetMap (primary/secondary)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'infra_local_roads',
    name: 'Local Roads',
    category: 'infrastructure',
    dataSource: 'OpenStreetMap (tertiary + Local LOD)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'infra_buildings',
    name: 'Buildings (Local LOD)',
    category: 'infrastructure',
    dataSource: 'OpenStreetMap Building Footprints',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'infra_settlements',
    name: 'Towns & Settlements',
    category: 'infrastructure',
    dataSource: 'OpenStreetMap Places + WorldCover 50',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'infra_public',
    name: 'Public Infrastructure',
    category: 'infrastructure',
    dataSource: 'Unavailable (district-wide)',
    available: false,
    unavailableReason: 'No district-wide public utility/hospital shapefile imported',
    defaultVisible: false,
    defaultOpacity: 1,
  },

  // --- D. ACCOMMODATION ---
  {
    id: 'accom_hotels',
    name: 'Hotels (225)',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (tourism=hotel)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: 'Accommodations (OSM)',
      type: 'categorical',
      swatches: [
        { color: '#a855f7', label: 'Hotels' },
        { color: '#ec4899', label: 'Guest Houses' },
        { color: '#14b8a6', label: 'Homestays / Hostels' },
        { color: '#f472b6', label: 'Chalets / Cottages' },
      ],
    },
  },
  {
    id: 'accom_guest_houses',
    name: 'Guest Houses (46)',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (tourism=guest_house)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'accom_homestays',
    name: 'Homestays / Hostels (26)',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (tourism=hostel)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'accom_chalets',
    name: 'Chalets / Cottages (8)',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (tourism=chalet)',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'accom_resorts',
    name: 'Resorts',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (0 records)',
    available: false,
    unavailableReason: '0 nodes tagged tourism=resort in Nilgiris OSM extract',
    defaultVisible: false,
    defaultOpacity: 1,
  },
  {
    id: 'accom_lodges',
    name: 'Lodges',
    category: 'accommodation',
    dataSource: 'OpenStreetMap (0 records)',
    available: false,
    unavailableReason: '0 nodes tagged tourism=alpine_hut/lodge in extract',
    defaultVisible: false,
    defaultOpacity: 1,
  },

  // --- E. FIRELINE AI ---
  {
    id: 'fire_active',
    name: 'Active Fire & Intensity',
    category: 'fireline',
    dataSource: 'Fireline Cellular Automaton Engine',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
    legend: {
      title: 'Actual Fire State',
      type: 'categorical',
      swatches: [
        { color: '#f97316', label: 'Burning (Active Flame)' },
        { color: '#ef4444', label: 'High-Intensity Fire' },
        { color: '#374151', label: 'Burned Scar' },
        { color: '#c4a668', label: 'Cleared Firebreak' },
      ],
    },
  },
  {
    id: 'fire_burned',
    name: 'Burned Area Scar',
    category: 'fireline',
    dataSource: 'Fireline Cellular Automaton Engine',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'fire_risk',
    name: 'Fire-Risk Zones',
    category: 'fireline',
    dataSource: 'Predictive AI / Heuristic Baseline',
    available: true,
    defaultVisible: true,
    supportsOpacity: true,
    defaultOpacity: 0.72,
    legend: {
      title: 'Estimated Fire Risk (Not Active Fire)',
      type: 'categorical',
      swatches: [
        { color: '#7e22ce', label: 'Moderate Risk' },
        { color: '#a855f7', label: 'High Risk' },
        { color: '#e879f9', label: 'Very High Risk' },
      ],
    },
  },
  {
    id: 'fire_spread',
    name: 'Predicted Fire Spread',
    category: 'fireline',
    dataSource: 'Monte Carlo Spread Forecaster',
    available: true,
    defaultVisible: true,
    supportsOpacity: true,
    defaultOpacity: 0.68,
    legend: {
      title: 'Predicted Spread (Forecast Only)',
      type: 'categorical',
      swatches: [{ color: '#38bdf8', label: 'Forecast Exposure Zone' }],
    },
  },
  {
    id: 'fire_units',
    name: 'Firefighting Units',
    category: 'fireline',
    dataSource: 'Autonomous Agent Fleet',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'fire_assets',
    name: 'Vulnerable Assets',
    category: 'fireline',
    dataSource: 'Vulnerable Region Identifier',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
  {
    id: 'fire_deployment',
    name: 'Resource Deployment Vectors',
    category: 'fireline',
    dataSource: 'Hungarian / Baseline Allocator',
    available: true,
    defaultVisible: true,
    defaultOpacity: 1,
  },
]

export function createInitialLayerState(): LayerStateMap {
  const out = {} as LayerStateMap
  for (const l of LAYER_REGISTRY) {
    out[l.id] = { visible: l.available && l.defaultVisible, opacity: l.defaultOpacity }
  }
  return out
}

export function setLayerVisibility(state: LayerStateMap, id: LayerId, visible: boolean): LayerStateMap {
  const def = LAYER_REGISTRY.find((l) => l.id === id)
  if (!def || !def.available) return state
  return { ...state, [id]: { ...state[id], visible } }
}

export function setCategoryVisibility(
  state: LayerStateMap,
  category: LayerCategory,
  visible: boolean,
): LayerStateMap {
  const next = { ...state }
  for (const l of LAYER_REGISTRY) {
    if (l.category === category && l.available) {
      next[l.id] = { ...next[l.id], visible }
    }
  }
  return next
}

export function setLayerOpacity(state: LayerStateMap, id: LayerId, opacity: number): LayerStateMap {
  return { ...state, [id]: { ...state[id], opacity: Math.max(0.1, Math.min(1, opacity)) } }
}

export function showAllAvailableLayers(state: LayerStateMap): LayerStateMap {
  const next = { ...state }
  for (const l of LAYER_REGISTRY) {
    if (l.available) next[l.id] = { ...next[l.id], visible: true }
  }
  return next
}

export function hideOptionalLayers(state: LayerStateMap): LayerStateMap {
  const next = { ...state }
  for (const l of LAYER_REGISTRY) {
    // Keep base 3D terrain visible so viewport never goes blank
    next[l.id] = { ...next[l.id], visible: l.id === 'terrain_3d' }
  }
  return next
}
