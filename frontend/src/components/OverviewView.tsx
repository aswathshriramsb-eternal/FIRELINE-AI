import {
  Activity,
  ArrowRight,
  BarChart3,
  BrainCircuit,
  Database,
  Globe2,
  Layers,
  Play,
  Server,
  ShieldAlert,
  Smartphone,
  Truck,
} from 'lucide-react'
import type { PredictionPayload, SimulationState, StaticForestData } from '../types'
import type { AIIntelligenceSubView } from './AIIntelligenceHub'
import { NexusBadge, NexusButton, NexusCard, NexusMetricStrip, NexusPageHeader } from './ui/NexusUI'

export type OverviewNavTarget =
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

interface OverviewViewProps {
  simState: SimulationState
  staticData: StaticForestData
  prediction: PredictionPayload | null
  onNavigate: (tab: OverviewNavTarget, aiSub?: AIIntelligenceSubView) => void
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
  const totalTravel = simState.units.reduce((sum, u) => sum + u.distance_km, 0)
  const regions = prediction?.vulnerable_regions ?? []

  const workspaceShortcuts: Array<{
    tab: OverviewNavTarget
    aiSub?: AIIntelligenceSubView
    title: string
    meta: string
    icon: typeof Layers
  }> = [
    { tab: 'district', title: 'Nilgiris District Twin', meta: '85.5 × 58 km DEM & OSM explorer', icon: Globe2 },
    { tab: 'ai', aiSub: 'risk', title: 'AI Intelligence Console', meta: 'Models 01–07, 09, 12', icon: BrainCircuit },
    { tab: 'incidents', title: 'Incident & Dual Alerts', meta: 'Model 08 + Ops & Community', icon: ShieldAlert },
    { tab: 'alert', title: 'FIRELINE ALERT Phone', meta: 'Virtual Android alert demo', icon: Smartphone },
    { tab: 'analytics', title: 'Simulation Analytics', meta: 'Time series & CSV/JSON export', icon: Activity },
    { tab: 'compare', title: 'Strategy Comparison', meta: 'Baseline vs MILP benchmarks', icon: BarChart3 },
    { tab: 'system', title: 'System & Model Registry', meta: 'Live probes & validation status', icon: Server },
    { tab: 'docs', title: 'Data & Methodology', meta: 'Provenance & user guide', icon: Database },
  ]

  return (
    <div className="nexus-enter flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-5 max-w-7xl w-full mx-auto">
      <NexusPageHeader
        title="FIRELINE AI Mission Command"
        description="Geospatial wildfire digital twin, probabilistic spread forecasting, and autonomous containment across the 6.4 × 6.4 km Ooty–Coonoor study grid."
        badges={
          <>
            <NexusBadge tone="cyan">
              <span className="w-1.5 h-1.5 rounded-full bg-agent" />
              Operational
            </NexusBadge>
            <NexusBadge tone={staticData.geo?.is_real_dem ? 'blue' : 'amber'}>
              {staticData.geo?.is_real_dem ? 'Nilgiris Real DEM + WorldCover' : 'Synthetic Demo Grid'}
            </NexusBadge>
            <NexusBadge tone={simState.contained ? 'cyan' : simState.metrics.burning_cells > 0 ? 'orange' : 'neutral'}>
              {simState.contained
                ? 'Containment Achieved'
                : simState.metrics.burning_cells > 0
                  ? `${simState.metrics.burning_cells} Active Fire Cells`
                  : 'Standby'}
            </NexusBadge>
          </>
        }
        actions={
          <>
            <NexusButton variant="secondary" onClick={onStep}>
              <Play className="w-3.5 h-3.5 text-agent" />
              Advance +10m Step
            </NexusButton>
            <NexusButton variant="primary" onClick={() => onNavigate('grid')}>
              Open 3D Digital Twin
              <ArrowRight className="w-3.5 h-3.5" />
            </NexusButton>
          </>
        }
      />

      {/* Unified Horizontal Telemetry Bar (replaces repetitive KPI cards) */}
      <NexusMetricStrip
        items={[
          {
            label: 'Burned Area',
            value: `${simState.metrics.burned_km2.toFixed(2)} km²`,
            sub: `${simState.metrics.burned_cells} / 4,096 cells`,
            toneClass: 'text-fire',
          },
          {
            label: 'Active Burning',
            value: `${simState.metrics.burning_cells} cells`,
            sub: `Step ${simState.step}/${simState.horizon_steps}`,
            toneClass: simState.metrics.burning_cells > 0 ? 'text-fire' : 'text-ink',
          },
          {
            label: 'Containment Status',
            value: simState.contained ? `Step ${simState.contained_step}` : 'Active Spread',
            sub: `Strategy: ${simState.strategy}`,
            toneClass: simState.contained ? 'text-agent' : 'text-depot',
          },
          {
            label: 'High / Critical Risk',
            value: `${highCritPct}%`,
            sub: `${regions.length} exposed regions`,
            toneClass: 'text-risk',
          },
          {
            label: 'Atmosphere',
            value: `${simState.weather.speed_ms.toFixed(1)} m/s · ${simState.weather.temp_c.toFixed(1)}°C`,
            sub: `Dir ${Math.round(simState.weather.to_deg)}° · RH ${Math.round(simState.weather.humidity_pct)}%`,
            toneClass: 'text-agent',
          },
          {
            label: 'Autonomous Fleet',
            value: `${readyUnits} / ${simState.units.length} Ready`,
            sub: `${totalTravel.toFixed(1)} km total travel`,
            toneClass: 'text-ink',
          },
        ]}
      />

      {/* Asymmetric Split Workspace: Priority Asset Exposure Table (Left 2/3) + Fleet & Workspaces (Right 1/3) */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5 items-start">
        <div className="lg:col-span-2 space-y-2.5">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-ink">Priority Vulnerable Regions (Model 04)</h3>
              <p className="text-[11px] text-muted">
                Ranked exposure across settlements, roads, and dense forest stands near active fire fronts
              </p>
            </div>
            <button
              onClick={() => onNavigate('ai', 'risk')}
              className="text-xs text-agent hover:underline cursor-pointer shrink-0"
            >
              Open AI Intelligence →
            </button>
          </div>

          <NexusCard className="overflow-hidden">
            {regions.length === 0 ? (
              <div className="p-6 text-xs text-muted">
                Advance the simulation or open AI Intelligence to compute ranked region exposure.
              </div>
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-xs tabular-nums">
                  <thead className="bg-charcoal border-b border-line text-muted">
                    <tr>
                      <th className="text-left py-2 px-3 font-medium">Region</th>
                      <th className="text-left py-2 px-2 font-medium">Category</th>
                      <th className="text-left py-2 px-2 font-medium">Threat</th>
                      <th className="text-right py-2 px-2 font-medium">Exposure</th>
                      <th className="text-right py-2 px-2 font-medium">Forecast Max</th>
                      <th className="text-right py-2 px-3 font-medium">Fire Dist.</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line/60">
                    {regions.slice(0, 7).map((r) => (
                      <tr key={r.region_id} className="hover:bg-charcoal/50 transition-colors">
                        <td className="py-2 px-3 font-medium text-ink">
                          {r.name}{' '}
                          <span className="text-[10px] font-mono text-muted">
                            ({r.centroid[0]},{r.centroid[1]})
                          </span>
                        </td>
                        <td className="py-2 px-2 text-muted capitalize">{r.asset_type.replace('_', ' ')}</td>
                        <td className="py-2 px-2">
                          <NexusBadge
                            tone={
                              r.threat_level === 'critical' || r.threat_level === 'high'
                                ? 'orange'
                                : r.threat_level === 'moderate'
                                  ? 'amber'
                                  : 'cyan'
                            }
                          >
                            {r.threat_level}
                          </NexusBadge>
                        </td>
                        <td className="py-2 px-2 text-right font-semibold text-ink">{r.exposure_score.toFixed(2)}</td>
                        <td className="py-2 px-2 text-right text-agent">
                          {Math.round(r.forecast_exposure_max * 100)}%
                        </td>
                        <td className="py-2 px-3 text-right text-muted">
                          {r.nearest_fire_km !== null ? `${r.nearest_fire_km.toFixed(2)} km` : '—'}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </NexusCard>
        </div>

        <div className="space-y-4">
          {/* Compact Fleet Readiness List */}
          <div className="space-y-2">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-ink flex items-center gap-1.5">
                <Truck className="w-3.5 h-3.5 text-electric" /> Fleet Readiness
              </h3>
              <button
                onClick={() => onNavigate('ai', 'resources')}
                className="text-xs text-agent hover:underline cursor-pointer"
              >
                MILP Ops →
              </button>
            </div>
            <div className="bg-charcoal border border-line rounded-lg divide-y divide-line/70 text-xs tabular-nums">
              {simState.units.map((u) => (
                <div key={u.id} className="px-3 py-2 flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <div className="font-medium text-ink truncate">{u.name}</div>
                    <div className="text-[10px] text-muted">
                      ({u.y}, {u.x}) · {u.charges}/{u.capacity} charges
                    </div>
                  </div>
                  <span
                    className={`text-[10px] font-medium px-2 py-0.5 rounded border ${
                      u.acted
                        ? 'bg-electric/15 border-electric/40 text-blue-200'
                        : u.cooldown > 0
                          ? 'bg-depot/15 border-depot/40 text-depot'
                          : 'bg-agent/12 border-agent/35 text-agent'
                    }`}
                  >
                    {u.status ?? (u.acted ? 'operating' : 'ready')}
                  </span>
                </div>
              ))}
            </div>
          </div>

          {/* Clean Hairline Workspace Directory */}
          <div className="space-y-2">
            <h3 className="text-sm font-semibold text-ink">Platform Workspaces</h3>
            <div className="bg-charcoal border border-line rounded-lg divide-y divide-line/70">
              {workspaceShortcuts.map((w) => {
                const Icon = w.icon
                return (
                  <button
                    key={`${w.tab}-${w.aiSub ?? ''}`}
                    onClick={() => onNavigate(w.tab, w.aiSub)}
                    className="w-full px-3 py-2 text-left flex items-center justify-between gap-2.5 hover:bg-panel transition-colors cursor-pointer"
                  >
                    <div className="flex items-center gap-2.5 min-w-0">
                      <Icon className="w-3.5 h-3.5 text-muted shrink-0" />
                      <div className="min-w-0">
                        <div className="text-xs font-medium text-ink truncate">{w.title}</div>
                        <div className="text-[10px] text-muted truncate">{w.meta}</div>
                      </div>
                    </div>
                    <ArrowRight className="w-3 h-3 text-muted shrink-0" />
                  </button>
                )
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
