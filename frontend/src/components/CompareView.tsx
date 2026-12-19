import { useState } from 'react'
import { BarChart3, Loader2, Play, Trash2 } from 'lucide-react'
import { api } from '../api'
import type {
  BatchCompareResponse,
  CompareResponse,
  SavedRun,
  ScenarioMeta,
  WeatherOverrides,
} from '../types'
import { PlotlyChart } from './PlotlyChart'

interface CompareViewProps {
  scenarios: ScenarioMeta[]
  currentScenario: string
  currentSeed: number
  currentOverrides: WeatherOverrides
  savedRuns: SavedRun[]
  onClearSavedRuns: () => void
}

export function CompareView({
  scenarios,
  currentScenario,
  currentSeed,
  currentOverrides,
  savedRuns,
  onClearSavedRuns,
}: CompareViewProps) {
  const [scenarioId, setScenarioId] = useState(currentScenario)
  const [seed, setSeed] = useState(currentSeed)
  const [numSeeds, setNumSeeds] = useState(10)
  const [loadingSingle, setLoadingSingle] = useState(false)
  const [loadingBatch, setLoadingBatch] = useState(false)
  const [single, setSingle] = useState<CompareResponse | null>(null)
  const [batch, setBatch] = useState<BatchCompareResponse | null>(null)
  const [error, setError] = useState<string | null>(null)

  const runSingle = async () => {
    setError(null)
    setLoadingSingle(true)
    try {
      const res = await api.compareSingle({
        scenario_id: scenarioId,
        seed,
        overrides: currentOverrides,
      })
      setSingle(res)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoadingSingle(false)
    }
  }

  const runBatch = async () => {
    setError(null)
    setLoadingBatch(true)
    try {
      const res = await api.compareBatch({ scenario_id: scenarioId, num_seeds: numSeeds })
      setBatch(res)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoadingBatch(false)
    }
  }

  return (
    <div className="space-y-4">
      <div className="bg-panel border border-line rounded-lg p-4 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-ink flex items-center gap-2">
            <BarChart3 className="w-4 h-4 text-fire" />
            Baseline vs Optimised Strategy Comparison
          </h2>
          <p className="text-xs text-muted mt-0.5">
            All strategies run live on identical initial conditions, ignitions, weather, and random seeds. No fabricated metrics.
          </p>
        </div>

        <div className="flex flex-wrap items-end gap-2">
          <label className="text-[11px] text-muted flex flex-col gap-1">
            Scenario
            <select
              value={scenarioId}
              onChange={(e) => setScenarioId(e.target.value)}
              className="bg-charcoal border border-line rounded px-2.5 py-1.5 text-xs text-ink"
            >
              {scenarios.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name}
                </option>
              ))}
            </select>
          </label>
          <label className="text-[11px] text-muted flex flex-col gap-1">
            Seed
            <input
              type="number"
              min={0}
              max={9999}
              value={seed}
              onChange={(e) => setSeed(Math.max(0, Number(e.target.value)))}
              className="w-20 bg-charcoal border border-line rounded px-2.5 py-1.5 text-xs text-ink tabular-nums"
            />
          </label>
          <button
            onClick={runSingle}
            disabled={loadingSingle}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-fire hover:bg-orange-400 text-[#120902] font-semibold text-xs disabled:opacity-50 cursor-pointer"
          >
            {loadingSingle ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Run Seed Comparison
          </button>

          <div className="h-7 w-px bg-line mx-1 hidden sm:block" />

          <label className="text-[11px] text-muted flex flex-col gap-1">
            Batch Seeds
            <input
              type="number"
              min={2}
              max={30}
              value={numSeeds}
              onChange={(e) => setNumSeeds(Math.max(2, Math.min(30, Number(e.target.value))))}
              className="w-16 bg-charcoal border border-line rounded px-2.5 py-1.5 text-xs text-ink tabular-nums"
            />
          </label>
          <button
            onClick={runBatch}
            disabled={loadingBatch}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded bg-purple-600 hover:bg-purple-500 text-white font-semibold text-xs disabled:opacity-50 cursor-pointer"
          >
            {loadingBatch ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <BarChart3 className="w-3.5 h-3.5" />}
            Run Multi-Seed Stats
          </button>
        </div>
      </div>

      {error && (
        <div className="bg-red-950/50 border border-red-700/60 text-red-200 rounded-lg px-3 py-2 text-xs">
          {error}
        </div>
      )}

      {!single && !batch && (
        <div className="bg-panel border border-dashed border-line rounded-lg p-10 text-center text-sm text-muted">
          Click <strong className="text-ink">Run Seed Comparison</strong> to execute Baseline, Optimised, and De-conflicted Greedy Ablation live on the same seed, or <strong className="text-ink">Run Multi-Seed Stats</strong> for paired Wilcoxon significance tests.
        </div>
      )}

      {single && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3 tabular-nums">
            {[
              ['Burned Area Change', single.delta.burned_km2_reduction_pct],
              ['Containment Time', single.delta.contain_time_reduction_pct],
              ['Charges Used', single.delta.charges_reduction_pct],
              ['Travel Distance', single.delta.travel_reduction_pct],
              ['Assets Burned', single.delta.assets_reduction_pct],
            ].map(([label, rawVal]) => {
              const val = Number(rawVal)
              const better = val > 0
              const worse = val < 0
              return (
                <div key={String(label)} className="bg-panel border border-line rounded-lg p-3">
                  <div className="text-[11px] text-muted">{label}</div>
                  <div className={`text-xl font-semibold mt-0.5 ${better ? 'text-safe' : worse ? 'text-amber-300' : 'text-ink'}`}>
                    {better ? `−${val}%` : worse ? `+${Math.abs(val)}%` : '0%'}
                  </div>
                  <div className="text-[10px] text-muted">seed {single.seed} vs baseline</div>
                </div>
              )
            })}
          </div>

          {/* Grouped Bar Chart: Baseline vs Optimised */}
          <div className="bg-panel border border-line rounded-lg p-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-1">
              Baseline vs Optimised Metric Comparison (Seed {single.seed})
            </h3>
            <PlotlyChart
              className="w-full h-56"
              data={[
                {
                  x: ['Burned (ha)', 'Contain (steps)', 'Charges Used', 'Travel (km)', 'Assignments'],
                  y: [
                    single.strategies.baseline.burned_ha,
                    single.strategies.baseline.contain_steps,
                    single.strategies.baseline.charges_used,
                    single.strategies.baseline.travel_km,
                    single.strategies.baseline.completed_assignments ?? single.strategies.baseline.charges_used,
                  ],
                  type: 'bar',
                  name: 'Baseline',
                  marker: { color: '#ef4444' },
                },
                {
                  x: ['Burned (ha)', 'Contain (steps)', 'Charges Used', 'Travel (km)', 'Assignments'],
                  y: [
                    single.strategies.optimised.burned_ha,
                    single.strategies.optimised.contain_steps,
                    single.strategies.optimised.charges_used,
                    single.strategies.optimised.travel_km,
                    single.strategies.optimised.completed_assignments ?? single.strategies.optimised.charges_used,
                  ],
                  type: 'bar',
                  name: 'Optimised',
                  marker: { color: '#22c55e' },
                },
              ]}
              layout={{
                barmode: 'group',
                yaxis: { gridcolor: '#222a32' },
                legend: { orientation: 'h', y: 1.15 },
                margin: { l: 44, r: 16, t: 28, b: 36 },
              }}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <div className="bg-panel border border-line rounded-lg p-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-1">
                Cumulative Burned Area (km²) — Seed {single.seed}
              </h3>
              <PlotlyChart
                className="w-full h-64"
                data={[
                  {
                    x: single.strategies.baseline.series_burned_km2.map((_, i) => +((i + 1) / 6).toFixed(2)),
                    y: single.strategies.baseline.series_burned_km2,
                    type: 'scatter',
                    mode: 'lines',
                    name: 'Baseline (Nearest)',
                    line: { color: '#ef4444', width: 2.3 },
                  },
                  {
                    x: single.strategies.optimised.series_burned_km2.map((_, i) => +((i + 1) / 6).toFixed(2)),
                    y: single.strategies.optimised.series_burned_km2,
                    type: 'scatter',
                    mode: 'lines',
                    name: 'Optimised (AI + Hungarian)',
                    line: { color: '#22c55e', width: 2.5 },
                  },
                  {
                    x: single.strategies.assign_only.series_burned_km2.map((_, i) => +((i + 1) / 6).toFixed(2)),
                    y: single.strategies.assign_only.series_burned_km2,
                    type: 'scatter',
                    mode: 'lines',
                    name: 'Ablation (Assign Only)',
                    line: { color: '#a855f7', width: 1.8, dash: 'dot' },
                  },
                ]}
                layout={{
                  xaxis: { title: 'Time (h)', gridcolor: '#222a32' },
                  yaxis: { title: 'Burned Area (km²)', gridcolor: '#222a32' },
                  legend: { orientation: 'h', y: 1.15 },
                  margin: { l: 48, r: 16, t: 28, b: 36 },
                }}
              />
            </div>

            <div className="bg-panel border border-line rounded-lg p-3 overflow-x-auto">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2">
                Single-Seed Strategy Breakdown (Seed {single.seed})
              </h3>
              <table className="w-full text-xs tabular-nums">
                <thead>
                  <tr className="border-b border-line text-muted">
                    <th className="text-left py-2">Metric</th>
                    <th className="text-right py-2 text-red-400">Baseline</th>
                    <th className="text-right py-2 text-purple-300">Assign Only</th>
                    <th className="text-right py-2 text-safe">Optimised</th>
                  </tr>
                </thead>
                <tbody>
                  {[
                    ['Burned Area (km²)', 'burned_km2'],
                    ['Burned Area (ha)', 'burned_ha'],
                    ['Containment (steps)', 'contain_steps'],
                    ['Containment (min)', 'contain_min'],
                    ['Charges Used', 'charges_used'],
                    ['Remaining Capacity', 'remaining_capacity'],
                    ['Completed Assignments', 'completed_assignments'],
                    ['Uncontained Active Cells', 'uncontained_active_cells'],
                    ['Travel Distance (km)', 'travel_km'],
                    ['Assets Burned', 'assets_burned'],
                    ['Firebreak Cells', 'firebreak_cells'],
                  ].map(([label, key]) => (
                    <tr key={key} className="border-b border-line/60 last:border-0">
                      <td className="py-2 text-ink">{label}</td>
                      <td className="py-2 text-right">{String(single.strategies.baseline[key as keyof typeof single.strategies.baseline])}</td>
                      <td className="py-2 text-right text-muted">{String(single.strategies.assign_only[key as keyof typeof single.strategies.assign_only])}</td>
                      <td className="py-2 text-right font-semibold text-safe">
                        {String(single.strategies.optimised[key as keyof typeof single.strategies.optimised])}
                      </td>
                    </tr>
                  ))}
                  <tr>
                    <td className="py-2 text-ink">Contained?</td>
                    <td className="py-2 text-right">{single.strategies.baseline.contained ? 'Yes' : 'No'}</td>
                    <td className="py-2 text-right">{single.strategies.assign_only.contained ? 'Yes' : 'No'}</td>
                    <td className="py-2 text-right font-semibold text-safe">
                      {single.strategies.optimised.contained ? 'Yes' : 'No'}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {batch && (
        <div className="bg-panel border border-line rounded-lg p-3 overflow-x-auto">
          <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Multi-Seed Paired Statistics ({batch.seeds} seeds · {batch.scenario_id})
            </h3>
            <div className="text-xs text-ink tabular-nums">
              Containment: <span className="text-red-400">{Math.round(batch.summary.containment_rate.baseline * 100)}%</span> →{' '}
              <span className="text-safe font-semibold">{Math.round(batch.summary.containment_rate.optimised * 100)}%</span> · Win Rate:{' '}
              <span className="text-safe font-semibold">{Math.round(batch.summary.win_rate_burned * 100)}%</span>
            </div>
          </div>
          <table className="w-full text-xs tabular-nums">
            <thead>
              <tr className="border-b border-line text-muted">
                <th className="text-left py-2">Metric</th>
                <th className="text-right py-2">Baseline (mean ± sd)</th>
                <th className="text-right py-2">Optimised (mean ± sd)</th>
                <th className="text-right py-2">Reduction</th>
                <th className="text-right py-2">95% CI (diff)</th>
                <th className="text-right py-2">Wilcoxon p</th>
              </tr>
            </thead>
            <tbody>
              {[
                ['Burned Area (km²)', batch.summary.burned_km2],
                ['Burned Area (ha)', batch.summary.burned_ha],
                ['Containment (steps)', batch.summary.contain_steps],
                ['Suppression Charges', batch.summary.charges_used],
                ['Travel Distance (km)', batch.summary.travel_km],
                ['Assets Burned', batch.summary.assets_burned],
              ].map(([label, m]) => {
                const metric = m as BatchCompareResponse['summary']['burned_km2']
                return (
                  <tr key={label as string} className="border-b border-line/60 last:border-0">
                    <td className="py-2 text-ink">{label as string}</td>
                    <td className="py-2 text-right">
                      {metric.baseline} ± {metric.baseline_sd}
                    </td>
                    <td className="py-2 text-right text-safe font-semibold">
                      {metric.optimised} ± {metric.optimised_sd}
                    </td>
                    <td className="py-2 text-right text-safe font-semibold">
                      {metric.improvement_pct >= 0 ? `−${metric.improvement_pct}%` : `+${Math.abs(metric.improvement_pct)}%`}
                    </td>
                    <td className="py-2 text-right text-muted">
                      [{metric.diff_ci95[0]}, {metric.diff_ci95[1]}]
                    </td>
                    <td className="py-2 text-right text-muted">{metric.wilcoxon_p}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      )}

      {/* Saved What-If snapshots */}
      {savedRuns.length > 0 && (
        <div className="bg-panel border border-line rounded-lg p-3 overflow-x-auto">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Saved What-If Scenario Snapshots ({savedRuns.length})
            </h3>
            <button
              onClick={onClearSavedRuns}
              className="inline-flex items-center gap-1 text-xs text-muted hover:text-red-400 cursor-pointer"
            >
              <Trash2 className="w-3.5 h-3.5" /> Clear
            </button>
          </div>
          <table className="w-full text-xs tabular-nums">
            <thead>
              <tr className="border-b border-line text-muted">
                <th className="text-left py-1.5">Run Label</th>
                <th className="text-right py-1.5">Steps</th>
                <th className="text-right py-1.5">Burned (km²)</th>
                <th className="text-right py-1.5">Charges</th>
                <th className="text-right py-1.5">Travel (km)</th>
                <th className="text-right py-1.5">Assets</th>
                <th className="text-right py-1.5">Contained</th>
              </tr>
            </thead>
            <tbody>
              {savedRuns.map((r) => (
                <tr key={r.id} className="border-b border-line/60 last:border-0">
                  <td className="py-1.5 text-ink">{r.label}</td>
                  <td className="py-1.5 text-right">{r.steps}</td>
                  <td className="py-1.5 text-right font-semibold text-fire">{r.burned_km2}</td>
                  <td className="py-1.5 text-right">{r.charges_used}</td>
                  <td className="py-1.5 text-right">{r.travel_km}</td>
                  <td className="py-1.5 text-right">{r.assets_burned}</td>
                  <td className="py-1.5 text-right">{r.contained ? 'Yes' : 'Active'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
