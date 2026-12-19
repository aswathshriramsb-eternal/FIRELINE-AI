import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  CloudFog,
  Database,
  Flame,
  Globe2,
  Layers,
  Play,
  Server,
  ShieldAlert,
  Thermometer,
  Trees,
  Truck,
  Wind,
} from 'lucide-react'
import type { PredictionPayload, SimulationState, StaticForestData } from '../types'
import { NexusBadge, NexusCard } from './ui/NexusUI'

type OverviewNavTarget =
  | 'grid'
  | 'district'
  | 'predict'
  | 'env'
  | 'resources'
  | 'hazards'
  | 'incidents'
  | 'analytics'
  | 'compare'
  | 'system'
  | 'docs'

interface OverviewViewProps {
  simState: SimulationState
  staticData: StaticForestData
  prediction: PredictionPayload | null
  onNavigate: (tab: OverviewNavTarget) => void
  onStep: () => void
}

export function OverviewView({
  simState,
  staticData,
  prediction,
  onNavigate,
  onStep,
}: OverviewViewProps) {
  const highCritPct = (
    simState.risk_distribution.high.pct + simState.risk_distribution.critical.pct
  ).toFixed(1)
  const readyUnits = simState.units.filter((u) => u.charges > 0 && u.cooldown === 0).length
  const topAsset = prediction?.vulnerable_regions?.[0]

  const launchCards: Array<{
    id: OverviewNavTarget
    title: string
    desc: string
    icon: typeof Layers
    tone: string
  }> = [
    {
      id: 'grid',
      title: 'Simulation Studio (64×64)',
      desc: 'Launch 3D/2D cellular automata twin, ignite cells, and deploy units.',
      icon: Layers,
      tone: 'text-agent',
    },
    {
      id: 'district',
      title: 'Nilgiris District Twin',
      desc: 'Multi-scale 85.5 × 58 km Copernicus DEM & OSM terrain explorer.',
      icon: Globe2,
      tone: 'text-electric',
    },
    {
      id: 'predict',
      title: 'Prediction Studio',
      desc: 'Ignition risk, spread forecast, Byram intensity & impact exposure.',
      icon: BrainCircuit,
      tone: 'text-risk',
    },
    {
      id: 'env',
      title: 'Environmental & Fuel Intel',
      desc: 'DEM slope, WorldCover vegetation & VPD fuel condition proxies.',
      icon: Trees,
      tone: 'text-agent',
    },
    {
      id: 'resources',
      title: 'Resource Operations (MILP)',
      desc: 'Fleet availability, travel estimates & optimal containment assignments.',
      icon: Truck,
      tone: 'text-electric',
    },
    {
      id: 'hazards',
      title: 'Smoke, Evacuation & Recovery',
      desc: 'Plume dispersion, OSM road risk & post-fire dNBR recovery.',
      icon: CloudFog,
      tone: 'text-depot',
    },
    {
      id: 'incidents',
      title: 'Incident Management',
      desc: 'Model 08 hotspot verification and [DEMO / SIMULATION] intake.',
      icon: ShieldAlert,
      tone: 'text-fire',
    },
    {
      id: 'compare',
      title: 'Analytics & Strategy Compare',
      desc: 'Baseline vs Optimised containment benchmarks & CSV/JSON export.',
      icon: BarChart3,
      tone: 'text-depot',
    },
    {
      id: 'system',
      title: 'System & Truthful Status',
      desc: 'Backend health, inference probes & Model 01–12 limitation registry.',
      icon: Server,
      tone: 'text-agent',
    },
    {
      id: 'docs',
      title: 'Docs & Methodology Centre',
      desc: 'Datasets, pipeline architecture, user guide, glossary & FAQs.',
      icon: Database,
      tone: 'text-muted',
    },
  ]

  return (
    <div className="nexus-enter flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-5 max-w-7xl w-full mx-auto">
      {/* Executive Command Banner (Quiet chrome, one crisp status indicator) */}
      <NexusCard className="p-4 lg:p-5 flex flex-wrap items-center justify-between gap-4">
        <div className="space-y-1.5">
          <div className="flex flex-wrap items-center gap-2 text-[11px] text-muted tabular-nums">
            <span className="inline-flex items-center gap-1.5 text-agent font-medium">
              <span className="w-1.5 h-1.5 rounded-full bg-agent" />
              Operational
            </span>
            <span>·</span>
            <span>{staticData.geo?.is_real_dem ? 'Nilgiris Real DEM (6.4×6.4 km)' : 'Synthetic Demo Grid'}</span>
            <span>·</span>
            <span className={simState.contained ? 'text-agent' : simState.metrics.burning_cells > 0 ? 'text-fire font-medium' : 'text-muted'}>
              {simState.contained
                ? 'Contained'
                : simState.metrics.burning_cells > 0
                  ? `${simState.metrics.burning_cells} Active Fire Cells`
                  : 'Standby'}
            </span>
          </div>
          <h2 className="text-lg font-semibold text-ink tracking-tight">
            FIRELINE AI Mission Command
          </h2>
          <p className="text-xs text-muted max-w-2xl leading-relaxed">
            Geospatial wildfire digital twin, probabilistic spread forecasting, and autonomous containment across the Ooty–Coonoor landscape.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={onStep}
            className="inline-flex items-center gap-1.5 px-3 py-2 rounded-md bg-charcoal border border-line hover:border-agent/60 hover:-translate-y-px active:translate-y-px transition-all duration-150 text-xs font-medium text-ink cursor-pointer"
          >
            <Play className="w-3.5 h-3.5 text-agent" />
            Advance +10m Step
          </button>
          <button
            onClick={() => onNavigate('grid')}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-md bg-electric hover:bg-blue-500 hover:-translate-y-px active:translate-y-px transition-all duration-150 text-xs font-semibold text-white cursor-pointer"
          >
            Open 3D Digital Twin
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>
      </NexusCard>

      {/* Live Operational Telemetry Strip */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <Flame className="w-3.5 h-3.5 text-fire" /> Burned Area & Perimeter
          </div>
          <div className="text-xl font-semibold text-ink tabular-nums">
            {simState.metrics.burned_km2.toFixed(2)} km²
          </div>
          <div className="text-[11px] text-muted tabular-nums">
            {simState.metrics.burned_cells} burned · {simState.metrics.burning_cells} burning · Step {simState.step}/{simState.horizon_steps}
          </div>
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <BrainCircuit className="w-3.5 h-3.5 text-risk" /> High / Critical Risk Exposure
          </div>
          <div className="text-xl font-semibold text-risk tabular-nums">
            {highCritPct}%
          </div>
          <div className="text-[11px] text-muted truncate">
            {topAsset ? `Top asset: ${topAsset.name} (${topAsset.threat_level})` : 'Heuristic risk layer active'}
          </div>
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <Wind className="w-3.5 h-3.5 text-agent" /> Atmospheric Conditions
          </div>
          <div className="text-xl font-semibold text-ink tabular-nums">
            {simState.weather.speed_ms.toFixed(1)} m/s
          </div>
          <div className="text-[11px] text-muted tabular-nums flex items-center gap-2">
            <span>Bearing {Math.round(simState.weather.to_deg)}°</span>
            <span className="inline-flex items-center gap-0.5">
              <Thermometer className="w-3 h-3 text-depot" /> {simState.weather.temp_c.toFixed(1)}°C
            </span>
            <span>RH {Math.round(simState.weather.humidity_pct)}%</span>
          </div>
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <Activity className="w-3.5 h-3.5 text-electric" /> Autonomous Fleet Status
          </div>
          <div className="text-xl font-semibold text-agent tabular-nums">
            {readyUnits} / {simState.units.length} Ready
          </div>
          <div className="text-[11px] text-muted tabular-nums">
            Strategy: <span className="text-ink capitalize">{simState.strategy}</span> · Travel {simState.units.reduce((sum, u) => sum + u.distance_km, 0).toFixed(1)} km
          </div>
        </NexusCard>
      </div>

      {/* Split Operational Workspace: Live Environment + Vulnerable Asset Snapshot vs Directory */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <NexusCard className="p-4 space-y-3">
          <div className="flex items-center justify-between border-b border-line pb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Top At-Risk Regions (Model 04)
            </h3>
            <button
              onClick={() => onNavigate('predict')}
              className="text-[11px] text-agent hover:underline cursor-pointer"
            >
              Open AI Console →
            </button>
          </div>
          {(prediction?.vulnerable_regions ?? []).length === 0 ? (
            <p className="text-xs text-muted">Run a simulation step or open AI Intelligence to inspect ranked asset exposure.</p>
          ) : (
            <div className="divide-y divide-line/60 text-xs">
              {(prediction?.vulnerable_regions ?? []).slice(0, 5).map((r) => (
                <div key={r.region_id} className="py-2 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-medium text-ink truncate">{r.name}</div>
                    <div className="text-[10px] text-muted capitalize">{r.asset_type.replace('_', ' ')}</div>
                  </div>
                  <NexusBadge
                    tone={
                      r.threat_level === 'critical' || r.threat_level === 'high'
                        ? 'orange'
                        : r.threat_level === 'moderate'
                          ? 'amber'
                          : 'cyan'
                    }
                  >
                    {r.threat_level} · {r.exposure_score.toFixed(2)}
                  </NexusBadge>
                </div>
              ))}
            </div>
          )}
        </NexusCard>

        <div className="lg:col-span-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2.5">
            Intelligence Workspaces
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {launchCards.map((c) => {
              const Icon = c.icon
              return (
                <button
                  key={c.id}
                  onClick={() => onNavigate(c.id)}
                  className="text-left bg-panel hover:bg-elevated border border-line hover:border-agent/50 hover:-translate-y-0.5 active:translate-y-0 rounded-lg p-3.5 transition-all duration-150 cursor-pointer flex items-start gap-3"
                >
                  <div className="p-2 rounded-md bg-charcoal border border-line shrink-0">
                    <Icon className={`w-4 h-4 ${c.tone}`} />
                  </div>
                  <div className="min-w-0 flex-1 space-y-0.5">
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-semibold text-ink">{c.title}</span>
                      <ArrowRight className="w-3.5 h-3.5 text-muted shrink-0" />
                    </div>
                    <div className="text-[11px] text-muted leading-snug">{c.desc}</div>
                  </div>
                </button>
              )
            })}
          </div>
        </div>
      </div>
    </div>
  )
}
