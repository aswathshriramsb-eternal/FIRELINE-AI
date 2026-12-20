import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import {
  Activity,
  BarChart3,
  Bell,
  BookmarkPlus,
  Box,
  BrainCircuit,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  Command,
  Compass,
  Crosshair,
  Database,
  Droplets,
  Flame,
  Globe2,
  Info,
  Layers,
  LayoutDashboard,
  Maximize2,
  Minimize2,
  PanelRightClose,
  PanelRightOpen,
  Pause,
  Play,
  RotateCcw,
  Server,
  ShieldAlert,
  Sliders,
  Smartphone,
  StepForward,
  Thermometer,
  Trees,
  Truck,
  Wind,
} from 'lucide-react'
import { api } from './api'
import { CommandPalette, type CommandItem } from './components/CommandPalette'
import { ForestCanvas } from './components/ForestCanvas'
import { GeographicControls } from './components/GeographicControls'
import { OverviewView } from './components/OverviewView'
import { SceneErrorBoundary } from './components/SceneErrorBoundary'
import { NexusConfirmModal, NexusMetricStrip } from './components/ui/NexusUI'
import { useVirtualPhone } from './context/VirtualPhoneContext'
import type { SelectedAreaInfo } from './components/twin3d/DistrictExplorer3D'
import type { AIIntelligenceSubView } from './components/AIIntelligenceHub'

const AIIntelligenceHub = lazy(() =>
  import('./components/AIIntelligenceHub').then((m) => ({ default: m.AIIntelligenceHub })),
)
const AnalyticsPanel = lazy(() => import('./components/AnalyticsPanel').then((m) => ({ default: m.AnalyticsPanel })))
const CompareView = lazy(() => import('./components/CompareView').then((m) => ({ default: m.CompareView })))
const DataSourcesView = lazy(() => import('./components/DataSourcesView').then((m) => ({ default: m.DataSourcesView })))
const FirelineAlertWorkspace = lazy(() =>
  import('./components/FirelineAlertWorkspace').then((m) => ({ default: m.FirelineAlertWorkspace })),
)
const IncidentsView = lazy(() => import('./components/IncidentsView').then((m) => ({ default: m.IncidentsView })))
const SystemHealthView = lazy(() => import('./components/SystemHealthView').then((m) => ({ default: m.SystemHealthView })))
const DistrictExplorer3D = lazy(() =>
  import('./components/twin3d/DistrictExplorer3D').then((m) => ({ default: m.DistrictExplorer3D })),
)
import type { InspectedEntity } from './components/CellInspector'
import type { SearchHit } from './components/LayerControlPanel'
import {
  createInitialLayerState,
  hideOptionalLayers,
  setCategoryVisibility,
  setLayerOpacity,
  setLayerVisibility,
  showAllAvailableLayers,
  type LayerCategory,
  type LayerId,
  type LayerStateMap,
} from './layers/layerRegistry'
import { Scene3D, type CameraPreset } from './components/twin3d/Scene3D'
import { buildEnvGrid, ENV_LAYER_ORDER, ENV_LAYERS, EnvGridStore, type EnvLayerId } from './env'
import type {
  CellDetail,
  DistrictOverviewData,
  MapLayer,
  PredictionCellExplain,
  PredictionPayload,
  SimulationState,
  StaticForestData,
  WeatherOverrides,
  ZoomScaleLevel,
} from './types'

type ActiveTab =
  | 'overview'
  | 'grid'
  | 'district'
  | 'ai'
  | 'incidents'
  | 'alert'
  | 'analytics'
  | 'compare'
  | 'system'
  | 'docs'

const DEFAULT_OVERRIDES: WeatherOverrides = {
  wind_speed_ms: null,
  wind_to_deg: null,
  temp_c: null,
  humidity_pct: null,
  moisture_offset_pct: 0,
}

const LAYER_OPTIONS: Array<{ id: MapLayer; label: string }> = [
  { id: 'forest', label: 'Forest' },
  { id: 'elevation', label: 'Elevation' },
  { id: 'fuel', label: 'Fuel' },
  { id: 'moisture', label: 'Moisture' },
  { id: 'wind_exposure', label: 'Wind Exp' },
  { id: 'ai_risk', label: 'AI Risk' },
  { id: 'spread_risk', label: 'Spread' },
  { id: 'vulnerability', label: 'Vuln.' },
]

function formatClock(minutes: number): string {
  const h = Math.floor(minutes / 60)
  const m = minutes % 60
  return `T+${h}h ${String(m).padStart(2, '0')}m`
}

export default function App() {
  const [staticData, setStaticData] = useState<StaticForestData | null>(null)
  const [simState, setSimState] = useState<SimulationState | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const [tab, setTab] = useState<ActiveTab>('grid')
  const [aiSubView, setAiSubView] = useState<AIIntelligenceSubView>('risk')
  const [overlaySections, setOverlaySections] = useState({ terrain: true, ai: true, sim: false })
  const [viewMode, setViewMode] = useState<'3d' | '2d'>('3d')
  const [cameraPreset, setCameraPreset] = useState<CameraPreset>('perspective')
  const [presetNonce, setPresetNonce] = useState(0)
  const [surface3D, setSurface3D] = useState<EnvLayerId>('terrain')
  const [showVegetation, setShowVegetation] = useState(true)
  const [elevationTint, setElevationTint] = useState(true)
  const [showIntensity, setShowIntensity] = useState(true)
  const [trackedUnitId, setTrackedUnitId] = useState<number | null>(null)
  const [playing, setPlaying] = useState(false)
  const [speedHz, setSpeedHz] = useState(2) // steps per second
  const [layer, setLayer] = useState<MapLayer>('forest')
  const [showRiskOverlay, setShowRiskOverlay] = useState(true)
  const [showForecastOverlay, setShowForecastOverlay] = useState(true)
  const [showUncertaintyOverlay, setShowUncertaintyOverlay] = useState(false)
  const [showAssetsOverlay, setShowAssetsOverlay] = useState(true)
  const [forecastHorizon, setForecastHorizon] = useState(12)
  const [prediction, setPrediction] = useState<PredictionPayload | null>(null)
  const [cellExplain, setCellExplain] = useState<PredictionCellExplain | null>(null)
  const [showVectors, setShowVectors] = useState(true)
  const [clickMode, setClickMode] = useState<'inspect' | 'ignite'>('inspect')
  const [selectedCell, setSelectedCell] = useState<[number, number] | null>(null)
  const [cellDetail, setCellDetail] = useState<CellDetail | null>(null)
  const [seedInput, setSeedInput] = useState(7)
  const [overrides, setOverrides] = useState<WeatherOverrides>(DEFAULT_OVERRIDES)
  const [snapshotToast, setSnapshotToast] = useState<string | null>(null)
  const [sidePanelOpen, setSidePanelOpen] = useState(true)
  const [overlaysOpen, setOverlaysOpen] = useState(false)
  const [rightTab, setRightTab] = useState<'controls' | 'inspector' | 'fleet'>('controls')
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false)
  const [notificationsOpen, setNotificationsOpen] = useState(false)
  const [cmdPaletteOpen, setCmdPaletteOpen] = useState(false)
  const [confirmClearSnapshotsOpen, setConfirmClearSnapshotsOpen] = useState(false)
  const virtualPhone = useVirtualPhone()
  const [mapExpanded, setMapExpanded] = useState(false)
  const [historyFrames, setHistoryFrames] = useState<SimulationState[]>([])
  const [replayStep, setReplayStep] = useState<number | null>(null)

  // Step 5 & 6: Multi-Scale Nilgiris District Explorer + Centralized Layer Registry
  const [layerState, setLayerState] = useState<LayerStateMap>(() => createInitialLayerState())
  const [districtOverview, setDistrictOverview] = useState<DistrictOverviewData | null>(null)
  const [districtZoomScale, setDistrictZoomScale] = useState<ZoomScaleLevel>('district')
  const [districtCamDist, setDistrictCamDist] = useState<number>(85)
  const [localLoading, setLocalLoading] = useState(false)
  const [selectAreaMode, setSelectAreaMode] = useState(false)
  const [selectedArea, setSelectedArea] = useState<SelectedAreaInfo | null>(null)
  const [confirmingArea, setConfirmingArea] = useState(false)
  const [inspectedEntity, setInspectedEntity] = useState<InspectedEntity | null>(null)
  const [districtCamCmd, setDistrictCamCmd] = useState<{
    preset: ZoomScaleLevel | 'reset' | 'focus'
    nonce: number
    focusKm?: [number, number]
  }>({ preset: 'district', nonce: 0 })

  const handleToggleLayer = useCallback((id: LayerId) => {
    setLayerState((prev) => setLayerVisibility(prev, id, !prev[id]?.visible))
  }, [])
  const handleToggleCategory = useCallback((cat: LayerCategory, visible: boolean) => {
    setLayerState((prev) => setCategoryVisibility(prev, cat, visible))
  }, [])
  const handleChangeOpacity = useCallback((id: LayerId, opacity: number) => {
    setLayerState((prev) => setLayerOpacity(prev, id, opacity))
  }, [])

  const steppingRef = useRef(false)

  // Decoupled Stage 1 Environmental Data Grid & integrity validation
  const envStore = useMemo(() => {
    if (!staticData || !simState) return null
    return new EnvGridStore(buildEnvGrid(staticData, simState))
  }, [staticData, simState])

  const envValidation = useMemo(() => (envStore ? envStore.validate() : null), [envStore])
  const selectedEnvCell = useMemo(
    () => (envStore && selectedCell ? envStore.getCell(selectedCell[0], selectedCell[1]) : null),
    [envStore, selectedCell],
  )

  // Initial load from live FastAPI backend
  useEffect(() => {
    let active = true
    api
      .getState(true)
      .then((data) => {
        if (!active) return
        if (data.static) setStaticData(data.static)
        setSimState(data)
        setSeedInput(data.seed)
        setOverrides(data.overrides)
      })
      .catch((e) => {
        if (!active) return
        setError(`Could not connect to simulation backend: ${String(e)}`)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const stepOnce = useCallback(async () => {
    if (steppingRef.current) return
    steppingRef.current = true
    try {
      const next = await api.step(1)
      setSimState(next)
      if (next.contained || next.step >= next.horizon_steps) {
        setPlaying(false)
      }
      if (selectedCell) {
        api.getCell(selectedCell[0], selectedCell[1]).then(setCellDetail).catch(() => {})
      }
    } catch (e) {
      setError(String(e))
      setPlaying(false)
    } finally {
      steppingRef.current = false
    }
  }, [selectedCell])

  // Playback loop driven by real backend CA calculations every tick
  useEffect(() => {
    if (!playing) return
    const ms = Math.max(120, Math.round(1000 / speedHz))
    const timer = window.setInterval(() => {
      void stepOnce()
    }, ms)
    return () => window.clearInterval(timer)
  }, [playing, speedHz, stepOnce])

  // Keyboard shortcuts: Space = Play/Pause, Right = Single Step
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName
      if (tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') return
      if (e.code === 'Space') {
        e.preventDefault()
        setPlaying((p) => !p)
      } else if (e.code === 'ArrowRight' && !playing) {
        e.preventDefault()
        void stepOnce()
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [playing, stepOnce])

  // Record simulation state frames for Time Machine scrubbing & feed Virtual Smartphone notifications
  useEffect(() => {
    if (!simState) return
    virtualPhone.syncWithSimulation(simState, staticData)
    setHistoryFrames((prev) => {
      if (simState.step === 0) return [simState]
      if (prev.some((f) => f.step === simState.step)) return prev
      return [...prev.slice(-144), simState]
    })
  }, [simState, staticData, virtualPhone.syncWithSimulation])

  const handleReset = async (opts?: {
    scenario_id?: string
    strategy?: string
    seed?: number
    auto_ignite?: boolean
    overrides?: WeatherOverrides
  }) => {
    setPlaying(false)
    setError(null)
    try {
      const next = await api.reset({
        seed: opts?.seed ?? seedInput,
        scenario_id: opts?.scenario_id ?? simState?.scenario_id,
        strategy: opts?.strategy ?? simState?.strategy,
        mode: simState?.mode,
        overrides: opts?.overrides ?? overrides,
        auto_ignite: opts?.auto_ignite ?? true,
      })
      setSimState(next)
      if (selectedCell) {
        api.getCell(selectedCell[0], selectedCell[1]).then(setCellDetail).catch(() => {})
      }
    } catch (e) {
      setError(String(e))
    }
  }

  // Refresh Stage 3 predictions automatically whenever simulation state or forecast horizon changes
  useEffect(() => {
    if (!simState) return
    let active = true
    api
      .getPredictions(forecastHorizon, 6)
      .then((res) => {
        if (active) setPrediction(res)
      })
      .catch(() => {
        // Ignore transient errors if backend is restarting
      })
    return () => {
      active = false
    }
  }, [
    simState?.step,
    simState?.seed,
    simState?.metrics.burning_cells,
    simState?.weather.speed_ms,
    simState?.weather.to_deg,
    simState?.weather.temp_c,
    simState?.weather.humidity_pct,
    forecastHorizon,
  ])

  const handleCellClick = async (y: number, x: number) => {
    setSelectedCell([y, x])
    if (clickMode === 'inspect') {
      setRightTab('inspector')
    } else if (clickMode === 'ignite') {
      try {
        const next = await api.ignite(y, x)
        setSimState(next)
      } catch (e) {
        setError(String(e))
      }
    }
    try {
      const [detail, exp] = await Promise.all([
        api.getCell(y, x),
        api.getPredictionCell(y, x, forecastHorizon),
      ])
      setCellDetail(detail)
      setCellExplain(exp)
    } catch {
      // ignore transient cell fetch errors
    }
  }

  const applyOverrides = async (patch: Partial<WeatherOverrides>) => {
    const updated = { ...overrides, ...patch }
    setOverrides(updated)
    try {
      const next = await api.updateConfig({ overrides: updated })
      setSimState(next)
    } catch (e) {
      setError(String(e))
    }
  }

  const handleModeChange = async (mode: 'simulation' | 'what_if') => {
    try {
      const next = await api.updateConfig({ mode })
      setSimState(next)
    } catch (e) {
      setError(String(e))
    }
  }

  const handleStrategyChange = async (strategy: 'baseline' | 'optimised' | 'assign_only') => {
    try {
      const next = await api.updateConfig({ strategy })
      setSimState(next)
    } catch (e) {
      setError(String(e))
    }
  }

  const handleDatasetSwitch = async (datasetId: 'nilgiris' | 'synthetic') => {
    if (staticData?.geo?.dataset_id === datasetId) return
    setPlaying(false)
    setError(null)
    setSelectedCell(null)
    setCellDetail(null)
    setCellExplain(null)
    try {
      const next = await api.switchDataset(datasetId)
      if (next.static) setStaticData(next.static)
      setSimState(next)
      setOverrides(next.overrides)
    } catch (e) {
      setError(String(e))
    }
  }

  const handleSaveSnapshot = async () => {
    if (!simState) return
    const label = `${simState.scenario_id} · ${simState.strategy} · s${simState.seed} (${simState.weather.speed_ms}m/s)`
    const res = await api.saveSnapshot(label)
    setSimState((prev) => (prev ? { ...prev, saved_runs: res.saved_runs } : prev))
    setSnapshotToast(`Saved snapshot #${res.snapshot.id}`)
    window.setTimeout(() => setSnapshotToast(null), 2200)
  }

  const handleClearSnapshots = async () => {
    const res = await api.clearSnapshots()
    setSimState((prev) => (prev ? { ...prev, saved_runs: res.saved_runs } : prev))
  }

  const handleLoadHackathonDemo = async () => {
    setPlaying(false)
    setError(null)
    try {
      const demo = await api.getDemoScenario()
      if (staticData?.geo?.dataset_id !== 'nilgiris') {
        const sw = await api.switchDataset('nilgiris')
        if (sw.static) setStaticData(sw.static)
      }
      const next = await api.reset({
        seed: demo.simulation.seed,
        scenario_id: demo.simulation.base_scenario_id,
        strategy: 'optimised',
        mode: 'what_if',
        ignitions: demo.simulation.ignitions,
        overrides: demo.weather_overrides,
        auto_ignite: false,
      })
      setSimState(next)
      setSeedInput(next.seed)
      setOverrides(next.overrides)
      setTab('grid')
      setViewMode('3d')
    } catch (e) {
      setError(`Failed to load demo scenario: ${String(e)}`)
    }
  }

  // Load multi-scale Nilgiris district overview when District Explorer tab is opened
  useEffect(() => {
    if (tab !== 'district' || districtOverview) return
    api
      .getDistrictOverview()
      .then(setDistrictOverview)
      .catch((e) => setError(`District overview unavailable: ${String(e)}`))
  }, [tab, districtOverview])

  const handleConfirmSelectedArea = async () => {
    if (!selectedArea) return
    setConfirmingArea(true)
    setPlaying(false)
    setError(null)
    try {
      const next = await api.selectSimulationArea(selectedArea.centerLat, selectedArea.centerLon)
      if (next.static) setStaticData(next.static)
      setSimState(next)
      setOverrides(next.overrides)
      setSelectedCell(null)
      setCellDetail(null)
      setCellExplain(null)
      setSelectAreaMode(false)
      setTab('grid')
      setViewMode('3d')
    } catch (e) {
      setError(String(e))
    } finally {
      setConfirmingArea(false)
    }
  }

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault()
        setCmdPaletteOpen((o) => !o)
      }
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [])

  if (loading) {
    return (
      <div className="h-screen flex items-center justify-center bg-obsidian text-ink">
        <div className="flex items-center gap-3 text-sm text-muted">
          <Flame className="w-5 h-5 text-fire" />
          Initializing FIRELINE AI 64×64 digital twin engine...
        </div>
      </div>
    )
  }

  if (!simState || !staticData) {
    return (
      <div className="h-screen flex items-center justify-center bg-obsidian p-6">
        <div className="max-w-md bg-panel border border-critical/50 rounded-lg p-5 text-sm text-critical">
          <div className="font-semibold mb-1">Backend Connection Error</div>
          <p className="text-xs text-ink/90">{error ?? 'Simulation state unavailable.'}</p>
        </div>
      </div>
    )
  }

  const activeWindSpeed = overrides.wind_speed_ms ?? simState.weather.speed_ms
  const activeWindDir = overrides.wind_to_deg ?? simState.weather.to_deg
  const activeTemp = overrides.temp_c ?? simState.weather.temp_c
  const activeHumidity = overrides.humidity_pct ?? simState.weather.humidity_pct
  const viewSim =
    replayStep !== null ? (historyFrames.find((f) => f.step === replayStep) ?? simState) : simState
  const hasActiveOverrides =
    overrides.wind_speed_ms !== null ||
    overrides.wind_to_deg !== null ||
    overrides.temp_c !== null ||
    overrides.humidity_pct !== null ||
    overrides.moisture_offset_pct !== 0

  const navItems: Array<{ id: ActiveTab; label: string; icon: typeof Layers }> = [
    { id: 'overview', label: 'Overview', icon: LayoutDashboard },
    { id: 'grid', label: 'Simulation Twin', icon: Layers },
    { id: 'district', label: 'Nilgiris Twin', icon: Globe2 },
    { id: 'ai', label: 'AI Intelligence', icon: BrainCircuit },
    { id: 'incidents', label: 'Incidents', icon: ShieldAlert },
    { id: 'alert', label: 'FIRELINE ALERT', icon: Smartphone },
    { id: 'analytics', label: 'Analytics', icon: Activity },
    { id: 'compare', label: 'Compare', icon: BarChart3 },
    { id: 'system', label: 'System & Models', icon: Server },
    { id: 'docs', label: 'Data & Docs', icon: Database },
  ]

  const commandItems: CommandItem[] = [
    ...navItems.map((n) => ({
      id: `nav-${n.id}`,
      group: 'Workspace',
      label: `Go to ${n.label}`,
      hint: 'Switch View',
      action: () => setTab(n.id),
    })),
    {
      id: 'ai-risk',
      group: 'AI Intelligence',
      label: 'Open Ignition & Spread (Models 01–04)',
      hint: 'AI Console',
      action: () => {
        setAiSubView('risk')
        setTab('ai')
      },
    },
    {
      id: 'ai-fuel',
      group: 'AI Intelligence',
      label: 'Open Fuel & Terrain (Model 06)',
      hint: 'AI Console',
      action: () => {
        setAiSubView('fuel')
        setTab('ai')
      },
    },
    {
      id: 'ai-ops',
      group: 'AI Intelligence',
      label: 'Open Resource Dispatch (Model 05 MILP)',
      hint: 'AI Console',
      action: () => {
        setAiSubView('resources')
        setTab('ai')
      },
    },
    {
      id: 'ai-hazards',
      group: 'AI Intelligence',
      label: 'Open Smoke, Routes & Recovery (Models 07, 09, 12)',
      hint: 'AI Console',
      action: () => {
        setAiSubView('hazards')
        setTab('ai')
      },
    },
    {
      id: 'sim-play',
      group: 'Simulation',
      label: playing ? 'Pause Simulation' : 'Start / Resume Simulation',
      hint: 'Playback',
      action: () => setPlaying((p) => !p),
    },
    {
      id: 'sim-step',
      group: 'Simulation',
      label: 'Advance +1 Step (10 min)',
      hint: 'Engine',
      action: () => void stepOnce(),
    },
    {
      id: 'sim-reset',
      group: 'Simulation',
      label: 'Reset Simulation Grid',
      hint: 'Engine',
      action: () => void handleReset({ auto_ignite: true }),
    },
    {
      id: 'ds-nilgiris',
      group: 'Dataset',
      label: 'Load Nilgiris Real DEM & ESA WorldCover',
      hint: 'Geospatial',
      action: () => void handleDatasetSwitch('nilgiris'),
    },
    {
      id: 'ds-synthetic',
      group: 'Dataset',
      label: 'Load Synthetic Challenge Grid',
      hint: 'Demo',
      action: () => void handleDatasetSwitch('synthetic'),
    },
  ]

  const systemNotifications = [
    {
      id: 'sim-status',
      title: simState.contained
        ? 'Wildfire Contained'
        : simState.metrics.burning_cells > 0
          ? `Active Burning Cells: ${simState.metrics.burning_cells}`
          : 'Simulation Standby',
      detail: `Step ${simState.step}/${simState.horizon_steps} · Burned ${simState.metrics.burned_km2.toFixed(2)} km²`,
      tone: simState.contained ? 'text-agent' : simState.metrics.burning_cells > 0 ? 'text-fire' : 'text-muted',
    },
    {
      id: 'dataset',
      title: staticData.geo?.is_real_dem ? 'Nilgiris Real DEM Active' : 'Synthetic Demo Dataset Active',
      detail: staticData.geo?.is_real_dem ? 'Copernicus DEM + ESA WorldCover 2021' : '64×64 synthetic terrain',
      tone: 'text-agent',
    },
    ...(hasActiveOverrides
      ? [{
          id: 'wx-override',
          title: 'What-If Weather Overrides Active',
          detail: `Wind ${activeWindSpeed.toFixed(1)} m/s · Temp ${activeTemp.toFixed(1)}°C`,
          tone: 'text-depot',
        }]
      : []),
    ...(error
      ? [{ id: 'api-err', title: 'API Warning', detail: error, tone: 'text-ember' }]
      : []),
  ]

  return (
    <div className="min-h-screen lg:h-screen flex flex-col bg-obsidian text-ink overflow-x-hidden lg:overflow-hidden">
      {/* Top NEXUS COMMAND Header (Quiet Chrome) */}
      <header className="shrink-0 h-13 px-4 bg-charcoal border-b border-line flex items-center justify-between gap-3 relative z-30">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-7 h-7 rounded-md bg-obsidian border border-line flex items-center justify-center shrink-0">
            <Flame className="w-4 h-4 text-fire" />
          </div>
          <div className="leading-tight truncate">
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-semibold tracking-tight text-ink">
                FIRELINE AI
              </h1>
              <span className="hidden sm:inline-block text-[11px] text-muted font-medium">
                · Nexus Command
              </span>
            </div>
            <p className="text-[11px] text-muted truncate">
              {staticData.geo?.is_real_dem
                ? 'Ooty–Coonoor, Nilgiris · 6.4×6.4 km Real DEM & ESA WorldCover'
                : '6.4 × 6.4 km Digital Twin · 64×64 cells (100 m) · Synthetic Demo'}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 shrink-0">
          <button
            onClick={() => setCmdPaletteOpen(true)}
            aria-label="Open command palette"
            className="hidden md:inline-flex items-center gap-1.5 px-2.5 py-1 rounded bg-obsidian border border-line hover:border-agent/50 text-[11px] text-muted hover:text-ink transition-colors cursor-pointer"
          >
            <Command className="w-3 h-3 text-muted" />
            <span>Commands</span>
            <kbd className="px-1 rounded bg-panel border border-line text-[9px] text-muted">Ctrl+K</kbd>
          </button>

          <span className="hidden md:inline-flex items-center gap-1.5 px-2 py-1 text-[11px] font-medium text-muted">
            <span className="w-1.5 h-1.5 rounded-full bg-agent" />
            Operational
          </span>

          <div className="hidden xl:flex items-center bg-obsidian border border-line rounded-md p-0.5 text-[11px]">
            <button
              onClick={() => void handleDatasetSwitch('nilgiris')}
              className={`px-2 py-1 rounded cursor-pointer transition-colors whitespace-nowrap ${
                staticData.geo?.dataset_id === 'nilgiris'
                  ? 'bg-electric text-white font-medium'
                  : 'text-muted hover:text-ink'
              }`}
            >
              Nilgiris (Real)
            </button>
            <button
              onClick={() => void handleDatasetSwitch('synthetic')}
              className={`px-2 py-1 rounded cursor-pointer transition-colors whitespace-nowrap ${
                staticData.geo?.dataset_id !== 'nilgiris'
                  ? 'bg-depot text-[#120902] font-semibold'
                  : 'text-muted hover:text-ink'
              }`}
            >
              Synthetic
            </button>
          </div>

          <div className="hidden sm:flex items-center bg-obsidian border border-line rounded-md p-0.5 text-[11px]">
            <button
              onClick={() => handleModeChange('simulation')}
              className={`px-2.5 py-1 rounded cursor-pointer transition-colors ${
                simState.mode === 'simulation'
                  ? 'bg-electric text-white font-medium'
                  : 'text-muted hover:text-ink'
              }`}
            >
              Simulation
            </button>
            <button
              onClick={() => handleModeChange('what_if')}
              className={`px-2.5 py-1 rounded cursor-pointer transition-colors ${
                simState.mode === 'what_if'
                  ? 'bg-risk text-white font-medium'
                  : 'text-muted hover:text-ink'
              }`}
            >
              What-If
            </button>
          </div>

          {/* Notifications Popover */}
          <div className="relative">
            <button
              onClick={() => setNotificationsOpen((o) => !o)}
              aria-label="System notifications"
              className="relative p-1.5 rounded-md bg-obsidian border border-line text-muted hover:text-ink transition-colors cursor-pointer"
            >
              <Bell className="w-4 h-4" />
              <span className="absolute -top-1 -right-1 w-4 h-4 rounded-full bg-fire text-[#120902] text-[9px] font-bold flex items-center justify-center tabular-nums">
                {virtualPhone.unreadCount > 0 ? virtualPhone.unreadCount : systemNotifications.length}
              </span>
            </button>
            {notificationsOpen && (
              <div className="absolute right-0 mt-2 w-72 bg-panel border border-line rounded-lg shadow-xl p-3 space-y-2 z-50">
                <div className="flex items-center justify-between text-xs font-semibold text-ink border-b border-line pb-1.5">
                  <span>System Activity & Mobile Feed</span>
                  <button onClick={() => setNotificationsOpen(false)} className="text-[11px] text-muted hover:text-ink cursor-pointer">
                    Close
                  </button>
                </div>
                <div className="space-y-1.5 max-h-60 overflow-y-auto">
                  {virtualPhone.notifications.slice(0, 2).map((vn) => (
                    <button
                      key={vn.id}
                      onClick={() => {
                        virtualPhone.openNotification(vn.id)
                        setNotificationsOpen(false)
                        setTab('alert')
                      }}
                      className="w-full text-left bg-charcoal hover:bg-elevated border border-electric/35 rounded p-2 text-[11px] cursor-pointer"
                    >
                      <div className="font-semibold text-fire truncate">{vn.title}</div>
                      <div className="text-muted text-[10px] mt-0.5 truncate">{vn.locationName} · {vn.severity}</div>
                    </button>
                  ))}
                  {systemNotifications.map((n) => (
                    <div key={n.id} className="bg-charcoal border border-line/70 rounded p-2 text-[11px]">
                      <div className={`font-semibold ${n.tone}`}>{n.title}</div>
                      <div className="text-muted text-[10px] mt-0.5">{n.detail}</div>
                    </div>
                  ))}
                </div>
                <button
                  onClick={() => {
                    setNotificationsOpen(false)
                    setTab('alert')
                  }}
                  className="w-full py-1.5 rounded bg-electric hover:bg-[#4386C9] text-ink text-[11px] font-medium cursor-pointer"
                >
                  Open FIRELINE ALERT Virtual Phone ({virtualPhone.unreadCount} unread)
                </button>
              </div>
            )}
          </div>

          <div className="text-right tabular-nums leading-tight pl-2 border-l border-line">
            <div className="text-xs font-semibold text-ink">{formatClock(simState.time_min)}</div>
            <div className="text-[10px] text-muted">
              Step {simState.step}/{simState.horizon_steps} ·{' '}
              <span className={simState.contained ? 'text-agent font-medium' : 'text-fire'}>
                {simState.contained ? 'Contained' : simState.metrics.burning_cells > 0 ? 'Active' : 'Standby'}
              </span>
            </div>
          </div>
        </div>
      </header>

      {/* Mobile & Tablet tab switcher */}
      <div className="lg:hidden shrink-0 flex items-center bg-charcoal border-b border-line px-2 py-1 gap-1 text-xs overflow-x-auto">
        {navItems.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            className={`shrink-0 px-2.5 py-1.5 rounded whitespace-nowrap cursor-pointer ${
              tab === t.id ? 'bg-panel text-agent font-medium border border-agent/30' : 'text-muted'
            }`}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="shrink-0 bg-critical/15 border-b border-critical/45 px-4 py-1.5 text-xs text-critical flex items-center justify-between">
          <span>{error}</span>
          <button onClick={() => setError(null)} className="underline ml-3 cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {/* Main Shell: Collapsible Left Sidebar + Workspace */}
      <div className="flex-1 min-h-0 flex">
        <aside
          aria-label="Primary navigation"
          className={`hidden lg:flex flex-col shrink-0 bg-charcoal border-r border-line transition-all duration-200 ${
            sidebarCollapsed ? 'w-14' : 'w-48'
          }`}
        >
          <div className="flex-1 py-2.5 px-2 space-y-1 overflow-y-auto">
            {navItems.map(({ id, label, icon: Icon }) => {
              const active = tab === id
              return (
                <button
                  key={id}
                  onClick={() => setTab(id)}
                  title={sidebarCollapsed ? label : undefined}
                  aria-current={active ? 'page' : undefined}
                  className={`w-full flex items-center gap-2.5 px-2.5 py-2 rounded-md text-xs transition-colors cursor-pointer ${
                    active
                      ? 'bg-panel text-ink font-semibold border border-agent/40 shadow-xs'
                      : 'text-muted hover:text-ink hover:bg-panel/50 border border-transparent'
                  }`}
                >
                  <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-agent' : 'text-muted'}`} />
                  {!sidebarCollapsed && (
                    <span className="truncate flex-1 text-left flex items-center justify-between gap-1">
                      <span>{label}</span>
                      {id === 'alert' && virtualPhone.unreadCount > 0 && (
                        <span className="px-1.5 py-0.2 rounded bg-fire text-[#120902] text-[9px] font-mono font-bold">
                          {virtualPhone.unreadCount}
                        </span>
                      )}
                    </span>
                  )}
                </button>
              )
            })}
          </div>
          <div className="p-2 border-t border-line">
            <button
              onClick={() => setSidebarCollapsed((c) => !c)}
              aria-label={sidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
              className="w-full flex items-center justify-center gap-2 px-2 py-1.5 rounded-md bg-obsidian border border-line text-[11px] text-muted hover:text-ink transition-colors cursor-pointer"
            >
              {sidebarCollapsed ? <ChevronRight className="w-4 h-4" /> : <><ChevronLeft className="w-4 h-4" /><span>Collapse</span></>}
            </button>
          </div>
        </aside>

        <div className="flex-1 min-w-0 min-h-0 flex flex-col">

      {/* Main Content */}
      {tab === 'overview' ? (
        <OverviewView
          simState={simState}
          staticData={staticData}
          prediction={prediction}
          onNavigate={(nextTab, nextAiSub) => {
            if (nextAiSub) setAiSubView(nextAiSub)
            setTab(nextTab)
          }}
          onStep={() => void stepOnce()}
        />
      ) : tab === 'grid' ? (
        <main className="flex-1 min-h-0 flex flex-col lg:flex-row">
          {/* LEFT CONTEXTUAL DRAWER: Collapsible Terrain, Vegetation & Predictive Overlays */}
          {overlaysOpen && !mapExpanded && (
            <aside className="w-full lg:w-60 shrink-0 bg-charcoal border-b lg:border-b-0 lg:border-r border-line overflow-y-auto p-3 space-y-2.5 text-xs">
              <div className="flex items-center justify-between border-b border-line pb-2">
                <span className="text-[11px] font-semibold text-ink">
                  Twin Layers &amp; Overlays
                </span>
                <button
                  onClick={() => setOverlaysOpen(false)}
                  className="text-[11px] text-muted hover:text-ink cursor-pointer"
                >
                  Close
                </button>
              </div>

              <div className="space-y-1.5">
                <button
                  onClick={() => setOverlaySections((s) => ({ ...s, terrain: !s.terrain }))}
                  className="w-full flex items-center justify-between text-[11px] font-medium text-muted hover:text-ink py-1 cursor-pointer"
                >
                  <span>Terrain &amp; Vegetation</span>
                  {overlaySections.terrain ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                </button>
                {overlaySections.terrain && (
                  <div className="space-y-1.5">
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink flex items-center gap-1.5">
                        <Trees className="w-3.5 h-3.5 text-agent" /> Forest Vegetation
                      </span>
                      <input
                        type="checkbox"
                        checked={showVegetation}
                        onChange={(e) => setShowVegetation(e.target.checked)}
                        className="accent-agent"
                      />
                    </label>
                    {surface3D === 'terrain' && (
                      <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                        <span className="text-ink">Altitude Shading</span>
                        <input
                          type="checkbox"
                          checked={elevationTint}
                          onChange={(e) => setElevationTint(e.target.checked)}
                          className="accent-depot"
                        />
                      </label>
                    )}
                    <label className="block space-y-1 pt-1">
                      <span className="text-[10px] text-muted">Camera Unit Follow</span>
                      <select
                        aria-label="Track Firefighting Unit"
                        value={trackedUnitId === null ? '' : String(trackedUnitId)}
                        onChange={(e) => setTrackedUnitId(e.target.value === '' ? null : Number(e.target.value))}
                        className="w-full bg-panel border border-line rounded px-2 py-1.5 text-[11px] text-agent"
                      >
                        <option value="">Free Camera</option>
                        {simState.units.map((u) => (
                          <option key={u.id} value={u.id}>
                            Track: {u.name}
                          </option>
                        ))}
                      </select>
                    </label>
                  </div>
                )}
              </div>

              <div className="space-y-1.5 pt-2 border-t border-line">
                <button
                  onClick={() => setOverlaySections((s) => ({ ...s, ai: !s.ai }))}
                  className="w-full flex items-center justify-between text-[11px] font-medium text-muted hover:text-ink py-1 cursor-pointer"
                >
                  <span>AI Risk &amp; Forecast</span>
                  {overlaySections.ai ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                </button>
                {overlaySections.ai && (
                  <div className="space-y-1.5">
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink flex items-center gap-1.5">
                        <ShieldAlert className="w-3.5 h-3.5 text-risk" /> Ignition Risk
                      </span>
                      <input
                        type="checkbox"
                        checked={showRiskOverlay}
                        onChange={(e) => setShowRiskOverlay(e.target.checked)}
                        className="accent-risk"
                      />
                    </label>
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink">Spread Forecast</span>
                      <input
                        type="checkbox"
                        checked={showForecastOverlay}
                        onChange={(e) => setShowForecastOverlay(e.target.checked)}
                        className="accent-agent"
                      />
                    </label>
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink">Vulnerable Assets</span>
                      <input
                        type="checkbox"
                        checked={showAssetsOverlay}
                        onChange={(e) => setShowAssetsOverlay(e.target.checked)}
                        className="accent-fire"
                      />
                    </label>
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink">Forecast Uncertainty</span>
                      <input
                        type="checkbox"
                        checked={showUncertaintyOverlay}
                        onChange={(e) => setShowUncertaintyOverlay(e.target.checked)}
                        className="accent-depot"
                      />
                    </label>
                    <label className="block space-y-1 pt-1">
                      <span className="text-[10px] text-muted">Forecast Horizon</span>
                      <select
                        aria-label="Forecast Horizon"
                        value={forecastHorizon}
                        onChange={(e) => setForecastHorizon(Number(e.target.value))}
                        className="w-full bg-panel border border-line rounded px-2 py-1.5 text-[11px] text-agent tabular-nums"
                      >
                        <option value={3}>30 minutes (3 steps)</option>
                        <option value={6}>1 hour (6 steps)</option>
                        <option value={12}>2 hours (12 steps)</option>
                        <option value={18}>3 hours (18 steps)</option>
                      </select>
                    </label>
                  </div>
                )}
              </div>

              <div className="space-y-1.5 pt-2 border-t border-line">
                <button
                  onClick={() => setOverlaySections((s) => ({ ...s, sim: !s.sim }))}
                  className="w-full flex items-center justify-between text-[11px] font-medium text-muted hover:text-ink py-1 cursor-pointer"
                >
                  <span>Simulation Indicators</span>
                  {overlaySections.sim ? <ChevronDown className="w-3.5 h-3.5" /> : <ChevronRight className="w-3.5 h-3.5" />}
                </button>
                {overlaySections.sim && (
                  <div className="space-y-1.5">
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink flex items-center gap-1.5">
                        <Flame className="w-3.5 h-3.5 text-fire" /> Fire Intensity
                      </span>
                      <input
                        type="checkbox"
                        checked={showIntensity}
                        onChange={(e) => setShowIntensity(e.target.checked)}
                        className="accent-fire"
                      />
                    </label>
                    <label className="flex items-center justify-between px-2.5 py-1.5 rounded bg-panel border border-line cursor-pointer">
                      <span className="text-ink">Dispatch Vectors</span>
                      <input
                        type="checkbox"
                        checked={showVectors}
                        onChange={(e) => setShowVectors(e.target.checked)}
                        className="accent-agent"
                      />
                    </label>
                  </div>
                )}
              </div>
            </aside>
          )}

          {/* LEFT / CENTER: Primary 64x64 Geospatial Simulation Canvas */}
          <section className="flex-1 min-w-0 min-h-0 flex flex-col p-3 gap-2">
            {/* Compact Single-Row Hairline Telemetry Strip */}
            <NexusMetricStrip
              className="shrink-0"
              items={[
                { label: 'Burned Area', value: `${simState.metrics.burned_km2.toFixed(2)} km²`, toneClass: 'text-fire' },
                { label: 'Burning Cells', value: String(simState.metrics.burning_cells), toneClass: 'text-fire' },
                {
                  label: 'Containment',
                  value: simState.contained ? `${simState.contained_step} steps` : 'Active',
                  toneClass: simState.contained ? 'text-agent' : 'text-depot',
                },
                { label: 'Units Ready', value: `${simState.metrics.units_available}/${simState.metrics.units_deployed}`, toneClass: 'text-agent' },
                { label: 'Charges Used', value: String(simState.metrics.charges_used) },
                { label: 'Travel Dist', value: `${simState.metrics.travel_km.toFixed(1)} km` },
              ]}
            />

            {/* Streamlined Essential Top Toolbar */}
            <div className="shrink-0 flex flex-wrap items-center justify-between gap-2">
              <div className="flex flex-wrap items-center gap-2">
                {/* 3D / 2D view switch */}
                <div className="flex items-center bg-charcoal border border-line rounded-md p-0.5 text-[11px]">
                  <button
                    onClick={() => setViewMode('3d')}
                    className={`inline-flex items-center gap-1 px-2.5 py-1 rounded cursor-pointer transition-colors ${
                      viewMode === '3d' ? 'bg-electric text-white font-medium' : 'text-muted hover:text-ink'
                    }`}
                  >
                    <Box className="w-3 h-3" /> 3D Twin
                  </button>
                  <button
                    onClick={() => setViewMode('2d')}
                    className={`inline-flex items-center gap-1 px-2.5 py-1 rounded cursor-pointer transition-colors ${
                      viewMode === '2d' ? 'bg-electric text-white font-medium' : 'text-muted hover:text-ink'
                    }`}
                  >
                    <Layers className="w-3 h-3" /> 2D Grid
                  </button>
                </div>

                {viewMode === '3d' ? (
                  <>
                    <div className="flex items-center gap-0.5 bg-charcoal border border-line rounded-md p-0.5 text-[11px]">
                      {([
                        ['perspective', 'Perspective'],
                        ['top', 'Top-Down'],
                        ['ridge', 'Ridge'],
                      ] as const).map(([id, label]) => (
                        <button
                          key={id}
                          onClick={() => {
                            setTrackedUnitId(null)
                            setCameraPreset(id)
                            setPresetNonce((n) => n + 1)
                          }}
                          className={`px-2 py-1 rounded cursor-pointer transition-colors ${
                            cameraPreset === id && trackedUnitId === null
                              ? 'bg-elevated text-ink font-medium'
                              : 'text-muted hover:text-ink'
                          }`}
                        >
                          {label}
                        </button>
                      ))}
                    </div>

                    <select
                      aria-label="3D Surface Layer"
                      value={surface3D}
                      onChange={(e) => setSurface3D(e.target.value as EnvLayerId)}
                      className="bg-charcoal border border-line rounded-md px-2.5 py-1 text-[11px] text-ink"
                    >
                      {ENV_LAYER_ORDER.map((id) => (
                        <option key={id} value={id}>
                          Surface: {ENV_LAYERS[id].label}
                        </option>
                      ))}
                    </select>
                  </>
                ) : (
                  <div className="flex flex-wrap items-center gap-1 bg-charcoal border border-line rounded-md p-0.5 text-[11px]">
                    {LAYER_OPTIONS.map((opt) => (
                      <button
                        key={opt.id}
                        onClick={() => setLayer(opt.id)}
                        className={`px-2 py-1 rounded transition-colors cursor-pointer ${
                          layer === opt.id
                            ? 'bg-electric text-white font-medium'
                            : 'text-muted hover:text-ink'
                        }`}
                      >
                        {opt.label}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                <button
                  onClick={() => setOverlaysOpen((o) => !o)}
                  aria-label="Toggle layers and overlays drawer"
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded border cursor-pointer transition-colors ${
                    overlaysOpen
                      ? 'bg-electric/20 border-electric text-agent font-medium'
                      : 'bg-charcoal border-line text-ink hover:border-agent/50'
                  }`}
                >
                  <Sliders className="w-3 h-3" />
                  Overlays
                </button>

                <div className="flex items-center bg-charcoal border border-line rounded p-0.5">
                  <button
                    onClick={() => setClickMode('inspect')}
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded cursor-pointer ${
                      clickMode === 'inspect' ? 'bg-electric text-white font-medium' : 'text-muted hover:text-ink'
                    }`}
                  >
                    <Info className="w-3 h-3" /> Inspect
                  </button>
                  <button
                    onClick={() => setClickMode('ignite')}
                    className={`inline-flex items-center gap-1 px-2 py-0.5 rounded cursor-pointer ${
                      clickMode === 'ignite' ? 'bg-fire text-[#120902] font-semibold' : 'text-muted hover:text-ink'
                    }`}
                  >
                    <Crosshair className="w-3 h-3" /> Ignite
                  </button>
                </div>

                <button
                  onClick={() => setMapExpanded((v) => !v)}
                  aria-label={mapExpanded ? 'Exit expanded map' : 'Expand map'}
                  className="inline-flex items-center gap-1 px-2 py-1 rounded border bg-charcoal border-line text-muted hover:text-ink cursor-pointer"
                >
                  {mapExpanded ? <Minimize2 className="w-3 h-3" /> : <Maximize2 className="w-3 h-3" />}
                  {mapExpanded ? 'Restore' : 'Focus'}
                </button>
                {!mapExpanded && (
                  <button
                    onClick={() => setSidePanelOpen((v) => !v)}
                    aria-label={sidePanelOpen ? 'Collapse side panel' : 'Open side panel'}
                    className="inline-flex items-center gap-1 px-2 py-1 rounded border bg-charcoal border-line text-muted hover:text-ink cursor-pointer"
                  >
                    {sidePanelOpen ? <PanelRightClose className="w-3 h-3" /> : <PanelRightOpen className="w-3 h-3" />}
                    Panel
                  </button>
                )}
              </div>
            </div>

            {/* Canvas Container (primary visual focus: 3D Twin or 2D Grid) */}
            <div className="flex-1 h-[500px] lg:h-auto min-h-[440px] relative">
              {/* Floating Wind Compass & Scale HUD (shown on sm+ so mobile viewport stays uncluttered) */}
              <div className="pointer-events-none hidden sm:flex absolute top-3 right-3 z-20 items-center gap-2.5 bg-charcoal border border-line rounded-md px-2.5 py-1.5 text-[11px] tabular-nums shadow-md">
                <div className="flex items-center gap-1.5">
                  <Compass
                    className="w-4 h-4 text-agent transition-transform duration-300"
                    style={{ transform: `rotate(${Math.round(activeWindDir)}deg)` }}
                  />
                  <div>
                    <div className="text-[10px] text-muted leading-none">WIND VECTOR</div>
                    <div className="font-semibold text-ink leading-tight">
                      {activeWindSpeed.toFixed(1)} m/s · {Math.round(activeWindDir)}°
                    </div>
                  </div>
                </div>
                <div className="h-6 w-px bg-line" />
                <div>
                  <div className="text-[10px] text-muted leading-none">GRID SCALE</div>
                  <div className="font-semibold text-agent leading-tight">6.4 km · 100 m/cell</div>
                </div>
              </div>

              <SceneErrorBoundary fallbackTitle="3D Simulation Twin Rendering Error">
                {viewMode === '3d' && envStore ? (
                <Scene3D
                  staticData={staticData}
                  simState={viewSim}
                  envGrid={envStore.grid}
                  surfaceLayer={surface3D}
                  prediction={prediction}
                  predictionLayers={{
                    showIgnitionRisk: showRiskOverlay && layerState.fire_risk.visible,
                    showForecastExposure: showForecastOverlay && layerState.fire_spread.visible,
                    showUncertainty: showUncertaintyOverlay,
                    showVulnerableAssets: showAssetsOverlay && layerState.fire_assets.visible,
                    riskOpacity: layerState.fire_risk.opacity,
                    spreadOpacity: layerState.fire_spread.opacity,
                  }}
                  showVegetation={showVegetation && layerState.env_forest.visible}
                  elevationTint={elevationTint}
                  showRiskOverlay={showRiskOverlay && layerState.fire_risk.visible}
                  showIntensity={showIntensity && layerState.fire_active.visible}
                  showVectors={showVectors && layerState.fire_deployment.visible}
                  cameraPreset={cameraPreset}
                  presetNonce={presetNonce}
                  trackedUnitId={trackedUnitId}
                  clickMode={clickMode}
                  selectedCell={selectedCell}
                  onCellClick={handleCellClick}
                />
              ) : (
                <ForestCanvas
                  staticData={staticData}
                  simState={viewSim}
                  layer={layer}
                  showRiskOverlay={showRiskOverlay}
                  showVectors={showVectors}
                  clickMode={clickMode}
                  selectedCell={selectedCell}
                  onCellClick={handleCellClick}
                />
              )}
              </SceneErrorBoundary>
            </div>

            {/* NEXUS COMMAND Bottom Simulation Control Bar */}
            <div className="shrink-0 bg-panel border border-line rounded-md px-3 py-1.5 flex flex-wrap items-center gap-2.5 text-[11px]">
              <div className="flex items-center gap-1">
                <button
                  onClick={() => setPlaying((p) => !p)}
                  aria-label={playing ? 'Pause simulation' : 'Play simulation'}
                  className={`inline-flex items-center gap-1 px-2.5 py-1 rounded font-semibold cursor-pointer transition-colors ${
                    playing ? 'bg-depot text-[#120902]' : 'bg-fire text-[#120902]'
                  }`}
                >
                  {playing ? <Pause className="w-3 h-3" /> : <Play className="w-3 h-3" />}
                  {playing ? 'Pause' : simState.step > 0 ? 'Resume' : 'Play'}
                </button>
                <button
                  onClick={() => void stepOnce()}
                  disabled={playing}
                  aria-label="Step forward 10 minutes"
                  className="inline-flex items-center gap-1 px-2 py-1 rounded bg-charcoal border border-line text-ink hover:border-agent/50 disabled:opacity-40 cursor-pointer"
                >
                  <StepForward className="w-3 h-3" /> +1
                </button>
                <button
                  onClick={() => void handleReset({ auto_ignite: true })}
                  aria-label="Reset simulation"
                  className="inline-flex items-center gap-1 px-2 py-1 rounded bg-charcoal border border-line text-muted hover:text-ink cursor-pointer"
                >
                  <RotateCcw className="w-3 h-3" />
                </button>
              </div>

              <select
                aria-label="Simulation speed"
                value={speedHz}
                onChange={(e) => setSpeedHz(Number(e.target.value))}
                className="bg-charcoal border border-line rounded px-1.5 py-1 text-[11px] text-agent tabular-nums"
              >
                <option value={1}>1x</option>
                <option value={2}>2x</option>
                <option value={4}>4x</option>
              </select>

              <select
                aria-label="Quick scenario preset"
                value={simState.scenario_id}
                onChange={(e) => void handleReset({ scenario_id: e.target.value })}
                className="bg-charcoal border border-line rounded px-2 py-1 text-[11px] text-ink max-w-[140px]"
              >
                {staticData.scenarios.map((sc) => (
                  <option key={sc.id} value={sc.id}>
                    {sc.name}
                  </option>
                ))}
              </select>

              <span className="text-muted tabular-nums whitespace-nowrap">
                {replayStep !== null ? 'Replay:' : 'Live:'}{' '}
                <strong className="text-ink">{formatClock(viewSim.time_min)}</strong> ({viewSim.step}/{viewSim.horizon_steps})
              </span>
              {historyFrames.length > 1 ? (
                <input
                  aria-label="Simulation Time Machine"
                  type="range"
                  min={0}
                  max={historyFrames.length - 1}
                  value={
                    replayStep !== null
                      ? Math.max(0, historyFrames.findIndex((f) => f.step === replayStep))
                      : historyFrames.length - 1
                  }
                  onChange={(e) => {
                    const idx = Number(e.target.value)
                    if (idx >= historyFrames.length - 1) setReplayStep(null)
                    else setReplayStep(historyFrames[idx]?.step ?? null)
                  }}
                  className="flex-1 min-w-[140px] accent-fire cursor-pointer"
                />
              ) : (
                <div className="flex-1 min-w-[140px] h-1.5 bg-obsidian rounded-full overflow-hidden border border-line/60">
                  <div
                    className={`h-full transition-all duration-200 ${viewSim.contained ? 'bg-safe' : 'bg-fire'}`}
                    style={{ width: `${Math.min(100, (viewSim.step / viewSim.horizon_steps) * 100)}%` }}
                  />
                </div>
              )}
              {replayStep !== null && (
                <button
                  onClick={() => setReplayStep(null)}
                  className="px-2 py-0.5 rounded bg-safe/15 border border-safe/50 text-safe text-[10px] font-medium cursor-pointer"
                >
                  Return to Live
                </button>
              )}
              <span className="text-risk tabular-nums whitespace-nowrap">
                High/Crit Risk: {(simState.risk_distribution.high.pct + simState.risk_distribution.critical.pct).toFixed(1)}%
              </span>
              <button
                onClick={() => setTab('compare')}
                className="text-xs font-medium text-fire hover:text-orange-300 cursor-pointer whitespace-nowrap"
              >
                Compare Strategies →
              </button>
            </div>

            {/* Legend & live step latency */}
            <div className="shrink-0 flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted">
              <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#286034] inline-block" />Healthy Forest</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#E58A42] inline-block" />Active Fire</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#D95757] inline-block" />High Intensity</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#32363c] inline-block" />Burned</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#c4a668] inline-block" />Firebreak</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-[#D5E2EC] inline-block" />Units (●Eng ■Crew ◆Heli)</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-xs bg-[#8A7BD4] inline-block" />AI High Risk</span>
                <span className="inline-flex items-center gap-1"><i className="w-2.5 h-2.5 rounded-full bg-[#E58A42] inline-block" />Depot</span>
              </div>
              <span className="tabular-nums text-[10px]">
                Engine step: {simState.step_compute_ms} ms · Seed {simState.seed}
              </span>
            </div>
          </section>

          {/* RIGHT: Command & What-If Control Panel */}
          {!mapExpanded && sidePanelOpen && (
          <aside className="w-full lg:w-[316px] shrink-0 bg-charcoal border-t lg:border-t-0 lg:border-l border-line flex flex-col min-h-0">
            {/* Sub-tab switcher: Controls | Inspector | Fleet */}
            <div className="shrink-0 grid grid-cols-3 gap-1 p-2 border-b border-line bg-obsidian/70 text-[11px]">
              {[
                { id: 'controls' as const, label: 'Controls', icon: Sliders },
                { id: 'inspector' as const, label: 'Inspector', icon: Info },
                { id: 'fleet' as const, label: `Fleet (${simState.units.length})`, icon: Truck },
              ].map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  onClick={() => setRightTab(id)}
                  className={`inline-flex items-center justify-center gap-1 py-1.5 rounded transition-colors cursor-pointer ${
                    rightTab === id
                      ? 'bg-panel text-agent font-semibold border border-agent/40'
                      : 'text-muted hover:text-ink border border-transparent'
                  }`}
                >
                  <Icon className="w-3 h-3" />
                  <span>{label}</span>
                </button>
              ))}
            </div>

            <div className="flex-1 overflow-y-auto p-3 space-y-3.5">
            {rightTab === 'controls' && (
              <>
            {/* Playback Controls */}
            <div className="bg-panel border border-line rounded-lg p-3 space-y-2.5">
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                  Simulation Controls
                </span>
                <span className="text-[10px] text-muted tabular-nums">
                  {speedHz} steps/s
                </span>
              </div>
              <div className="grid grid-cols-3 gap-1.5">
                <button
                  onClick={() => setPlaying((p) => !p)}
                  className={`col-span-2 inline-flex items-center justify-center gap-1.5 py-2 rounded font-semibold text-xs cursor-pointer transition-colors ${
                    playing
                      ? 'bg-amber-500 hover:bg-amber-400 text-[#140e02]'
                      : 'bg-fire hover:bg-orange-400 text-[#140902]'
                  }`}
                >
                  {playing ? <Pause className="w-3.5 h-3.5" /> : <Play className="w-3.5 h-3.5" />}
                  {playing ? 'Pause' : simState.step > 0 ? 'Resume' : 'Start'}
                </button>
                <button
                  onClick={() => void stepOnce()}
                  disabled={playing}
                  title="Advance 1 step (10 min)"
                  className="inline-flex items-center justify-center gap-1 py-2 rounded bg-charcoal hover:bg-line border border-line text-xs text-ink disabled:opacity-40 cursor-pointer"
                >
                  <StepForward className="w-3.5 h-3.5" /> +1
                </button>
              </div>
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => void handleReset({ auto_ignite: true })}
                  className="flex-1 inline-flex items-center justify-center gap-1 py-1.5 rounded bg-charcoal hover:bg-line border border-line text-xs text-ink cursor-pointer"
                >
                  <RotateCcw className="w-3 h-3" /> Reset
                </button>
                <button
                  onClick={() => void handleReset({ auto_ignite: false })}
                  className="flex-1 py-1.5 rounded bg-charcoal hover:bg-line border border-line text-xs text-muted hover:text-ink cursor-pointer"
                >
                  Clear Fire
                </button>
              </div>

              <div className="flex items-center justify-between gap-2 pt-0.5 text-[11px]">
                <label className="text-muted flex items-center gap-1.5 flex-1">
                  Speed
                  <select
                    value={speedHz}
                    onChange={(e) => setSpeedHz(Number(e.target.value))}
                    className="flex-1 bg-charcoal border border-line rounded px-1.5 py-1 text-xs text-ink"
                  >
                    <option value={1}>1× (1/s)</option>
                    <option value={2}>2× (2/s)</option>
                    <option value={4}>4× (4/s)</option>
                    <option value={8}>8× (8/s)</option>
                  </select>
                </label>
                <label className="text-muted flex items-center gap-1.5">
                  Seed
                  <input
                    type="number"
                    min={0}
                    max={9999}
                    value={seedInput}
                    onChange={(e) => setSeedInput(Math.max(0, Number(e.target.value)))}
                    onBlur={() => {
                      if (seedInput !== simState.seed) void handleReset({ seed: seedInput })
                    }}
                    className="w-16 bg-charcoal border border-line rounded px-1.5 py-1 text-xs text-ink tabular-nums"
                  />
                </label>
              </div>
            </div>

            {/* Strategy & Scenario */}
            <div className="bg-panel border border-line rounded-lg p-3 space-y-2.5">
              <div className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                Agent Strategy & Scenario
              </div>
              <div className="grid grid-cols-3 gap-1 text-[11px]">
                {[
                  { id: 'optimised' as const, label: 'Optimised' },
                  { id: 'baseline' as const, label: 'Baseline' },
                  { id: 'assign_only' as const, label: 'Assign Only' },
                ].map((s) => (
                  <button
                    key={s.id}
                    onClick={() => void handleStrategyChange(s.id)}
                    className={`py-1.5 rounded border text-center cursor-pointer transition-colors ${
                      simState.strategy === s.id
                        ? s.id === 'optimised'
                          ? 'bg-agent/15 border-agent/50 text-agent font-semibold'
                          : s.id === 'baseline'
                            ? 'bg-fire/15 border-fire/50 text-fire font-semibold'
                            : 'bg-risk/15 border-risk/50 text-risk font-semibold'
                        : 'bg-charcoal border-line text-muted hover:text-ink'
                    }`}
                  >
                    {s.label}
                  </button>
                ))}
              </div>
              <select
                aria-label="Weather scenario"
                value={simState.scenario_id}
                onChange={(e) => void handleReset({ scenario_id: e.target.value })}
                className="w-full bg-charcoal border border-line rounded px-2 py-1.5 text-xs text-ink"
              >
                {staticData.scenarios.map((sc) => (
                  <option key={sc.id} value={sc.id}>
                    {sc.name}
                  </option>
                ))}
              </select>
            </div>

            {/* Live Environmental / What-If Controls */}
            <div
              className={`rounded-lg p-3 space-y-2.5 border ${
                simState.mode === 'what_if'
                  ? 'bg-risk/10 border-risk/50'
                  : 'bg-panel border-line'
              }`}
            >
              <div className="flex items-center justify-between">
                <span className="text-[11px] font-medium text-muted flex items-center gap-1.5">
                  <Wind className="w-3.5 h-3.5 text-depot" />
                  Atmosphere {simState.mode === 'what_if' ? '(What-If)' : ''}
                </span>
                {hasActiveOverrides && (
                  <button
                    onClick={() => void applyOverrides(DEFAULT_OVERRIDES)}
                    className="text-[10px] text-risk hover:underline cursor-pointer"
                  >
                    Use Dataset
                  </button>
                )}
              </div>

              <div className="space-y-2 text-[11px] tabular-nums">
                <label className="block">
                  <div className="flex justify-between mb-0.5">
                    <span className="text-muted">Wind Speed</span>
                    <span className="text-ink font-medium">{activeWindSpeed.toFixed(1)} m/s</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={25}
                    step={0.5}
                    value={activeWindSpeed}
                    onChange={(e) => void applyOverrides({ wind_speed_ms: Number(e.target.value) })}
                    className="w-full accent-fire"
                  />
                </label>

                <label className="block">
                  <div className="flex justify-between mb-0.5">
                    <span className="text-muted">Wind Direction (toward)</span>
                    <span className="text-ink font-medium">{Math.round(activeWindDir)}°</span>
                  </div>
                  <input
                    type="range"
                    min={0}
                    max={355}
                    step={5}
                    value={activeWindDir}
                    onChange={(e) => void applyOverrides({ wind_to_deg: Number(e.target.value) })}
                    className="w-full accent-depot"
                  />
                </label>

                <label className="block">
                  <div className="flex justify-between mb-0.5">
                    <span className="text-muted inline-flex items-center gap-1">
                      <Thermometer className="w-3 h-3 text-fire" /> Temperature
                    </span>
                    <span className="text-ink font-medium">{activeTemp.toFixed(1)} °C</span>
                  </div>
                  <input
                    type="range"
                    min={10}
                    max={48}
                    step={0.5}
                    value={activeTemp}
                    onChange={(e) => void applyOverrides({ temp_c: Number(e.target.value) })}
                    className="w-full accent-fire"
                  />
                </label>

                <label className="block">
                  <div className="flex justify-between mb-0.5">
                    <span className="text-muted inline-flex items-center gap-1">
                      <Droplets className="w-3 h-3 text-agent" /> Humidity
                    </span>
                    <span className="text-ink font-medium">{Math.round(activeHumidity)}%</span>
                  </div>
                  <input
                    type="range"
                    min={5}
                    max={95}
                    step={1}
                    value={activeHumidity}
                    onChange={(e) => void applyOverrides({ humidity_pct: Number(e.target.value) })}
                    className="w-full accent-agent"
                  />
                </label>

                <label className="block">
                  <div className="flex justify-between mb-0.5">
                    <span className="text-muted">Fuel Moisture Shift</span>
                    <span className="text-ink font-medium">
                      {overrides.moisture_offset_pct >= 0 ? '+' : ''}
                      {overrides.moisture_offset_pct}%
                    </span>
                  </div>
                  <input
                    type="range"
                    min={-15}
                    max={20}
                    step={1}
                    value={overrides.moisture_offset_pct}
                    onChange={(e) =>
                      void applyOverrides({ moisture_offset_pct: Number(e.target.value) })
                    }
                    className="w-full accent-electric"
                  />
                </label>
              </div>

              <button
                onClick={() => void handleSaveSnapshot()}
                className="w-full inline-flex items-center justify-center gap-1.5 py-1.5 rounded bg-charcoal hover:bg-line border border-line text-xs text-ink cursor-pointer"
              >
                <BookmarkPlus className="w-3.5 h-3.5 text-electric" />
                {snapshotToast ?? 'Save Scenario Snapshot'}
              </button>
            </div>
              </>
            )}

            {rightTab === 'inspector' && (
            <div className="bg-panel border border-line rounded-lg p-3">
              <div className="flex items-center justify-between gap-2 mb-1.5">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-muted">
                  Cell Inspector {selectedCell ? `(${selectedCell[0]}, ${selectedCell[1]})` : ''}
                </div>
                {envValidation && (
                  <span
                    title={`Grid integrity: ${envValidation.cellCount}/${envValidation.expectedCells} cells`}
                    className={`text-[9px] px-1.5 py-0.5 rounded font-mono font-medium uppercase ${
                      envValidation.valid
                        ? 'bg-electric/15 text-agent'
                        : 'bg-critical/20 text-critical'
                    }`}
                  >
                    {envValidation.valid ? `${envValidation.cellCount} cells ok` : 'grid err'}
                  </span>
                )}
              </div>
              {selectedEnvCell ? (
                <div className="space-y-1 text-[11px] tabular-nums">
                  <div className="text-ink font-medium pb-1 border-b border-line/60 flex justify-between gap-1">
                    <span className="truncate">{selectedEnvCell.vegetation_type_name}</span>
                    <span className="uppercase text-[10px] text-fire shrink-0">{selectedEnvCell.fire_state_name}</span>
                  </div>
                  <div className="grid grid-cols-2 gap-x-3 gap-y-1 pt-0.5">
                    <div className="flex justify-between"><span className="text-muted">Cell ID</span><span>#{selectedEnvCell.cell_id} ({selectedEnvCell.cell_code})</span></div>
                    <div className="flex justify-between"><span className="text-muted">Row, Col</span><span>{selectedEnvCell.row}, {selectedEnvCell.column}</span></div>
                    <div className="flex justify-between"><span className="text-muted">Elev</span><span>{selectedEnvCell.elevation} m</span></div>
                    <div className="flex justify-between"><span className="text-muted">Slope</span><span>{selectedEnvCell.slope}°</span></div>
                    <div className="flex justify-between"><span className="text-muted">Veg Dens</span><span>{selectedEnvCell.vegetation_density}</span></div>
                    <div className="flex justify-between"><span className="text-muted">Fuel Load</span><span>{selectedEnvCell.fuel_load}</span></div>
                    <div className="flex justify-between"><span className="text-muted">Moisture</span><span>{selectedEnvCell.moisture}%</span></div>
                    <div className="flex justify-between"><span className="text-muted">Wind Exp</span><span>{selectedEnvCell.wind_exposure}×</span></div>
                    {cellDetail && (
                      <>
                        <div className="flex justify-between"><span className="text-muted">Temp</span><span>{cellDetail.temperature}°C</span></div>
                        <div className="flex justify-between"><span className="text-muted">AI Risk</span><span className="text-fire font-mono">{cellDetail.ignition_risk}</span></div>
                      </>
                    )}
                  </div>
                  <div className="pt-1 border-t border-line/50 text-[10px] text-muted flex flex-col gap-0.5 tabular-nums">
                  {cellDetail?.lat !== undefined && cellDetail?.lon !== undefined && (
                      <div className="flex justify-between text-agent">
                        <span>WGS84</span>
                        <span>{cellDetail.lat.toFixed(5)}°N, {cellDetail.lon.toFixed(5)}°E</span>
                      </div>
                    )}
                    {cellDetail?.land_cover_name && (
                      <div className="flex justify-between">
                        <span>WorldCover</span>
                        <span className="text-ink">{cellDetail.land_cover_name} ({cellDetail.land_cover_code})</span>
                      </div>
                    )}
                    {cellDetail?.data_confidence !== undefined && (
                      <div className="flex justify-between">
                        <span>Data Conf.</span>
                        <span className="text-agent">{Math.round(cellDetail.data_confidence * 100)}%</span>
                      </div>
                    )}
                    <div className="flex items-center justify-between">
                      <span>100 m × 100 m cell</span>
                      <span className={staticData.geo?.is_real_dem ? 'text-agent' : 'text-depot'}>
                        {staticData.geo?.is_real_dem ? 'Real DEM + WorldCover' : 'Synthetic demo data'}
                      </span>
                    </div>
                  </div>
                  {cellExplain && (
                    <div className="mt-1.5 p-2 rounded bg-risk/10 border border-risk/35 text-[10px] space-y-1">
                      <div className="flex items-center justify-between font-semibold text-risk">
                        <span>PREDICTION (NOT ACTUAL FIRE)</span>
                        <span className="uppercase">{cellExplain.ignition_category}</span>
                      </div>
                      <p className="text-ink/90 leading-snug">{cellExplain.ignition_reason}</p>
                      <div className="flex justify-between text-agent tabular-nums pt-0.5">
                        <span>Forecast ({cellExplain.forecast_horizon_min}m): {Math.round(cellExplain.forecast_exposure * 100)}%</span>
                        <span>Conf: {Math.round(cellExplain.forecast_confidence * 100)}%</span>
                      </div>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-[11px] text-muted">
                  Click any cell on the 64×64 grid to inspect cell ID, coordinates, elevation, slope, vegetation density, moisture, fuel load, and wind exposure.
                </p>
              )}
            </div>
            )}

            {rightTab === 'fleet' && (
              <div className="space-y-2">
                {simState.units.map((u) => (
                  <div key={u.id} className="bg-panel border border-line rounded-lg p-2.5 text-[11px] space-y-1.5">
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-ink">{u.name}</span>
                      <span className="px-1.5 py-0.5 rounded bg-obsidian border border-line text-[10px] uppercase text-agent">
                        {u.status ?? u.mode}
                      </span>
                    </div>
                    <div className="grid grid-cols-3 gap-1 text-[10px] text-muted tabular-nums">
                      <span>Pos ({u.y},{u.x})</span>
                      <span>Cap {u.charges}/{u.capacity}</span>
                      <span>Travel {u.distance_km.toFixed(1)} km</span>
                    </div>
                    <button
                      onClick={() => setTrackedUnitId(trackedUnitId === u.id ? null : u.id)}
                      className={`w-full py-1 rounded border text-[10px] font-medium cursor-pointer transition-colors ${
                        trackedUnitId === u.id
                          ? 'bg-electric border-agent text-white'
                          : 'bg-charcoal border-line text-muted hover:text-ink'
                      }`}
                    >
                      {trackedUnitId === u.id ? 'Tracking Camera Active' : 'Track Unit in 3D'}
                    </button>
                  </div>
                ))}
              </div>
            )}
            </div>
          </aside>
          )}
        </main>
      ) : tab === 'district' ? (
        <main className="flex-1 min-h-0 flex flex-col lg:flex-row">
          <section className="flex-1 min-w-0 h-[540px] lg:h-auto min-h-[440px] p-3">
            {districtOverview ? (
              <SceneErrorBoundary fallbackTitle="3D Nilgiris District Rendering Error">
                <Suspense fallback={<div className="h-full flex items-center justify-center bg-panel border border-line rounded-lg text-xs text-muted">Loading 3D District Explorer...</div>}>
                  <DistrictExplorer3D
                overview={districtOverview}
                layerState={layerState}
                selectAreaMode={selectAreaMode}
                selectedArea={selectedArea}
                selectedEntity={inspectedEntity}
                cameraCommand={districtCamCmd}
                onZoomScaleChange={(sc, dist) => {
                  setDistrictZoomScale(sc)
                  setDistrictCamDist(dist)
                }}
                onLocalLoadingChange={setLocalLoading}
                onSelectArea={(area) => {
                  setSelectedArea(area)
                  setInspectedEntity({
                    kind: 'terrain_cell',
                    title: 'Selected 6.4×6.4 km Sim Center',
                    lat: area.centerLat,
                    lon: area.centerLon,
                    elevationM: area.elevM,
                    dataSource: 'Copernicus DEM GLO-30 (EPSG:32643)',
                  })
                }}
                onInspectEntity={setInspectedEntity}
                  />
                </Suspense>
              </SceneErrorBoundary>
            ) : (
              <div className="h-full flex items-center justify-center bg-panel border border-line rounded-lg text-sm text-muted">
                Loading full Nilgiris District multi-scale 3D environment...
              </div>
            )}
          </section>
          <GeographicControls
            zoomScale={districtZoomScale}
            camDistKm={districtCamDist}
            overview={districtOverview}
            layerState={layerState}
            localLoading={localLoading}
            selectAreaMode={selectAreaMode}
            selectedArea={selectedArea}
            confirmingArea={confirmingArea}
            inspectedEntity={inspectedEntity}
            onNavigateScale={(preset) =>
              setDistrictCamCmd((prev) => ({
                preset,
                nonce: prev.nonce + 1,
                focusKm: selectedArea ? [selectedArea.xKm, selectedArea.zKm] : undefined,
              }))
            }
            onNavigateToCoords={(xKm, zKm) =>
              setDistrictCamCmd((prev) => ({
                preset: 'focus',
                nonce: prev.nonce + 1,
                focusKm: [xKm, zKm],
              }))
            }
            onToggleLayer={handleToggleLayer}
            onToggleCategory={handleToggleCategory}
            onChangeOpacity={handleChangeOpacity}
            onShowAllLayers={() => setLayerState((prev) => showAllAvailableLayers(prev))}
            onHideOptionalLayers={() => setLayerState((prev) => hideOptionalLayers(prev))}
            onResetLayers={() => setLayerState(createInitialLayerState())}
            onSelectSearchHit={(hit: SearchHit) => {
              setDistrictCamCmd((prev) => ({
                preset: 'focus',
                nonce: prev.nonce + 1,
                focusKm: [hit.xKm, hit.zKm],
              }))
              if (hit.kind === 'accommodation') {
                setInspectedEntity({
                  kind: 'accommodation',
                  name: hit.label,
                  category: hit.accomKind ?? 'hotel',
                  lat: hit.lat,
                  lon: hit.lon,
                  elevM: 0,
                  xKm: hit.xKm,
                  zKm: hit.zKm,
                  phone: hit.phone,
                  website: hit.website,
                  dataSource: 'OpenStreetMap',
                })
              } else {
                setInspectedEntity({
                  kind: 'place',
                  name: hit.label,
                  category: hit.sub,
                  lat: hit.lat,
                  lon: hit.lon,
                  elevM: 0,
                  xKm: hit.xKm,
                  zKm: hit.zKm,
                  dataSource: 'OpenStreetMap',
                })
              }
            }}
            onToggleSelectArea={() => setSelectAreaMode((v) => !v)}
            onConfirmArea={() => void handleConfirmSelectedArea()}
            onCancelArea={() => {
              setSelectAreaMode(false)
              setSelectedArea(null)
            }}
            onClearInspected={() => setInspectedEntity(null)}
          />
        </main>
      ) : tab === 'ai' ? (
        <main className="flex-1 min-h-0 flex flex-col">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading AI Intelligence Console...</div>}>
            <AIIntelligenceHub
              subView={aiSubView}
              onSubViewChange={setAiSubView}
              prediction={prediction}
              horizon={forecastHorizon}
              onHorizonChange={setForecastHorizon}
              simState={simState}
              staticData={staticData}
              onOpenCompare={() => setTab('compare')}
            />
          </Suspense>
        </main>
      ) : tab === 'incidents' ? (
        <main className="flex-1 min-h-0 flex flex-col max-w-7xl w-full mx-auto">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading Incident Management...</div>}>
            <IncidentsView />
          </Suspense>
        </main>
      ) : tab === 'alert' ? (
        <main className="flex-1 min-h-0 flex flex-col">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading FIRELINE ALERT Virtual Phone...</div>}>
            <FirelineAlertWorkspace
              onOpenSimulationTwin={() => setTab('grid')}
              onOpenIncidents={() => setTab('incidents')}
            />
          </Suspense>
        </main>
      ) : tab === 'system' ? (
        <main className="flex-1 min-h-0 flex flex-col max-w-7xl w-full mx-auto">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading System Health...</div>}>
            <SystemHealthView />
          </Suspense>
        </main>
      ) : tab === 'analytics' ? (
        <main className="nexus-enter flex-1 overflow-y-auto p-4 lg:p-6 max-w-7xl w-full mx-auto">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading Analytics...</div>}>
            <AnalyticsPanel simState={simState} staticData={staticData} />
          </Suspense>
        </main>
      ) : tab === 'compare' ? (
        <main className="nexus-enter flex-1 overflow-y-auto p-4 lg:p-6 max-w-7xl w-full mx-auto">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading Strategy Comparison...</div>}>
            <CompareView
              scenarios={staticData.scenarios}
              currentScenario={simState.scenario_id}
              currentSeed={simState.seed}
              currentOverrides={overrides}
              savedRuns={simState.saved_runs}
              onClearSavedRuns={() => setConfirmClearSnapshotsOpen(true)}
            />
          </Suspense>
        </main>
      ) : (
        <main className="nexus-enter flex-1 overflow-y-auto p-4 lg:p-6 max-w-7xl w-full mx-auto">
          <Suspense fallback={<div className="p-8 text-center text-xs text-muted">Loading Data Sources & Docs...</div>}>
            <DataSourcesView
              staticData={staticData}
              onLoadHackathonDemo={() => void handleLoadHackathonDemo()}
            />
          </Suspense>
        </main>
      )}
        </div>
      </div>

      <CommandPalette
        open={cmdPaletteOpen}
        onClose={() => setCmdPaletteOpen(false)}
        items={commandItems}
      />
      <NexusConfirmModal
        open={confirmClearSnapshotsOpen}
        title="Clear Saved Scenario Snapshots?"
        description="This will remove all saved simulation comparison snapshots from the current session."
        confirmLabel="Clear Snapshots"
        onCancel={() => setConfirmClearSnapshotsOpen(false)}
        onConfirm={() => {
          setConfirmClearSnapshotsOpen(false)
          void handleClearSnapshots()
        }}
      />
    </div>
  )
}
