import { useEffect, useState } from 'react'
import { AlertTriangle, BarChart3, Navigation, RefreshCw, Truck } from 'lucide-react'
import { api } from '../api'
import type { SimulationState } from '../types'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

interface ResourceInfo {
  unit_id: number
  name: string
  kind: string
  row: number
  col: number
  available: boolean
  operational_status: string
  speed_cells_per_step: number
  capacity: number
  charges_remaining: number
  cooldown_remaining: number
}

interface RecommendationInfo {
  unit_id: number
  unit_name: string
  target_row: number
  target_col: number
  travel_distance_km: number
  objective_score: number
  reason: string
}

interface Model05Payload {
  model_id: string
  solver: string
  milp_status: number
  disclaimer: string
  timestamp_utc: string
  reassessment_needed: boolean
  reassessment_reasons: string[]
  resources: ResourceInfo[]
  recommendations: RecommendationInfo[]
}

export function ResourceOpsView({
  simState,
  onOpenCompare,
}: {
  simState: SimulationState
  onOpenCompare: () => void
}) {
  const [data, setData] = useState<Model05Payload | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refresh = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = (await api.getModel05Recommend(8)) as unknown as Model05Payload
      setData(res)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refresh()
  }, [simState.step, simState.strategy])

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-4 max-w-7xl w-full mx-auto">
      <NexusPageHeader
        title="Resource Operations & Containment Optimisation"
        description="Mixed-Integer Linear Programming (MILP) risk-aware assignment across fire engines, hand crews, and helicopters under operational capacity and cooldown constraints."
        icon={<Truck className="w-4 h-4 text-agent" />}
        badges={
          <>
            <NexusBadge tone="blue">MODEL 05 · MILP SOLVER</NexusBadge>
            <NexusBadge tone="cyan">STRATEGY: {simState.strategy.toUpperCase()}</NexusBadge>
            <NexusBadge tone="amber">STRAIGHT-LINE GRID TRAVEL</NexusBadge>
          </>
        }
        actions={
          <>
            <NexusButton variant="primary" onClick={onOpenCompare}>
              <BarChart3 className="w-3.5 h-3.5" />
              Compare Baseline vs Optimised
            </NexusButton>
            <NexusButton variant="secondary" onClick={() => void refresh()}>
              <RefreshCw className="w-3.5 h-3.5" />
              Re-Optimise
            </NexusButton>
          </>
        }
      />

      {error && (
        <div className="p-3 rounded-md bg-critical/15 border border-critical/45 text-xs text-critical">{error}</div>
      )}

      <div className="p-3 rounded-lg bg-depot/10 border border-depot/40 flex items-center gap-2 text-xs text-ink">
        <AlertTriangle className="w-4 h-4 text-depot shrink-0" />
        <span>
          {data?.disclaimer ?? 'SIMULATION DECISION-SUPPORT PROTOTYPE — travel distances reflect Euclidean 100 m grid steps, not real-world dispatch.'}
        </span>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Live MILP Optimal Recommendations */}
        <NexusCard className="overflow-hidden">
          <div className="px-4 py-2.5 border-b border-line bg-charcoal/70 flex items-center justify-between text-xs font-semibold text-ink">
            <span className="flex items-center gap-1.5">
              <Navigation className="w-3.5 h-3.5 text-electric" />
              Optimal Resource Assignments ({data?.recommendations?.length ?? 0})
            </span>
            <span className="text-[10px] font-normal text-muted tabular-nums">
              Solver: {data?.solver ?? 'scipy.optimize.milp'}
            </span>
          </div>
          {loading ? (
            <div className="p-4 text-xs text-muted">Solving MILP assignment...</div>
          ) : (data?.recommendations ?? []).length === 0 ? (
            <div className="p-4 text-xs text-muted">
              No active priority fire targets currently require new assignment.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs tabular-nums">
                <thead className="border-b border-line text-muted bg-charcoal/40">
                  <tr>
                    <th className="text-left py-2 px-3">Unit</th>
                    <th className="text-left py-2 px-2">Target Cell</th>
                    <th className="text-right py-2 px-2">Est. Travel</th>
                    <th className="text-right py-2 px-2">Score</th>
                    <th className="text-left py-2 px-3">Rationale</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line/60">
                  {(data?.recommendations ?? []).map((rec) => (
                    <tr key={`${rec.unit_id}-${rec.target_row}-${rec.target_col}`} className="hover:bg-charcoal/50">
                      <td className="py-2 px-3 font-medium text-ink">{rec.unit_name}</td>
                      <td className="py-2 px-2 text-fire font-mono">({rec.target_row}, {rec.target_col})</td>
                      <td className="py-2 px-2 text-right">{rec.travel_distance_km.toFixed(2)} km</td>
                      <td className="py-2 px-2 text-right text-agent font-semibold">{rec.objective_score.toFixed(3)}</td>
                      <td className="py-2 px-3 text-[11px] text-muted">{rec.reason}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </NexusCard>

        {/* Fleet Status Table */}
        <NexusCard className="overflow-hidden">
          <div className="px-4 py-2.5 border-b border-line bg-charcoal/70 flex items-center justify-between text-xs font-semibold text-ink">
            <span>Available Firefighting Fleet ({simState.units.length} Units)</span>
            <span className="text-[10px] font-normal text-muted tabular-nums">
              Total Fleet Travel: {simState.metrics.travel_km.toFixed(1)} km
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs tabular-nums">
              <thead className="border-b border-line text-muted bg-charcoal/40">
                <tr>
                  <th className="text-left py-2 px-3">Unit</th>
                  <th className="text-left py-2 px-2">Type</th>
                  <th className="text-left py-2 px-2">Position</th>
                  <th className="text-right py-2 px-2">Charges</th>
                  <th className="text-right py-2 px-2">CD</th>
                  <th className="text-left py-2 px-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-line/60">
                {simState.units.map((u) => (
                  <tr key={u.id} className="hover:bg-charcoal/50">
                    <td className="py-2 px-3 font-medium text-ink">{u.name}</td>
                    <td className="py-2 px-2 text-muted capitalize">{u.kind}</td>
                    <td className="py-2 px-2 font-mono text-muted">({u.y}, {u.x})</td>
                    <td className="py-2 px-2 text-right">{u.charges}/{u.capacity}</td>
                    <td className="py-2 px-2 text-right text-muted">{u.cooldown}</td>
                    <td className="py-2 px-3">
                      <NexusBadge tone={u.charges > 0 && u.cooldown === 0 ? 'cyan' : 'amber'}>
                        {u.status ?? u.mode}
                      </NexusBadge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </NexusCard>
      </div>
    </div>
  )
}
