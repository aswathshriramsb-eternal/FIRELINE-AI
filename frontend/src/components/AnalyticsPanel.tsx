import { Download, FileSpreadsheet } from 'lucide-react'
import type { SimulationState, StaticForestData } from '../types'
import { PlotlyChart } from './PlotlyChart'

interface AnalyticsPanelProps {
  simState: SimulationState
  staticData: StaticForestData
}

function triggerDownload(filename: string, content: string, mime: string) {
  const blob = new Blob([content], { type: mime })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  a.remove()
  URL.revokeObjectURL(url)
}

export function AnalyticsPanel({ simState, staticData }: AnalyticsPanelProps) {
  const hist = simState.history
  const xHours = hist.map((h) => +(h.time_min / 60).toFixed(2))
  const burnedKm2 = hist.map((h) => h.burned_km2)
  const burningCells = hist.map((h) => h.burning_cells)
  const rd = simState.risk_distribution
  const report = staticData.model_info.report

  const exportCsv = () => {
    const header = 'step,time_min,burned_km2,burned_cells,burning_cells'
    const rows = hist.map((h) =>
      [h.step, h.time_min, h.burned_km2.toFixed(4), h.burned_cells, h.burning_cells].join(','),
    )
    triggerDownload(
      `fireline_sim_${simState.scenario_id}_seed${simState.seed}.csv`,
      [header, ...rows].join('\n'),
      'text/csv;charset=utf-8;',
    )
  }

  const exportJson = () => {
    const payload = {
      exported_at: new Date().toISOString(),
      dataset_id: staticData.geo?.dataset_id ?? 'synthetic',
      scenario_id: simState.scenario_id,
      seed: simState.seed,
      strategy: simState.strategy,
      step: simState.step,
      time_min: simState.time_min,
      contained: simState.contained,
      metrics: simState.metrics,
      risk_distribution: simState.risk_distribution,
      units: simState.units,
      history: simState.history,
    }
    triggerDownload(
      `fireline_report_${simState.scenario_id}_seed${simState.seed}.json`,
      JSON.stringify(payload, null, 2),
      'application/json;charset=utf-8;',
    )
  }

  return (
    <div className="space-y-4">
      <div className="bg-panel border border-line rounded-lg px-3.5 py-2.5 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold text-ink">
            Simulation Analytics & Metric Export
          </h2>
          <p className="text-[11px] text-muted tabular-nums">
            Scenario: <span className="text-ink font-medium">{simState.scenario_id}</span> · Seed {simState.seed} · Strategy:{' '}
            <span className="text-safe font-medium">{simState.strategy}</span> · Burned{' '}
            {simState.metrics.burned_km2.toFixed(2)} km² ({((simState.metrics.burned_cells / 4096) * 100).toFixed(1)}%)
          </p>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={exportCsv}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded bg-charcoal border border-line hover:border-safe/60 text-xs text-ink cursor-pointer"
          >
            <FileSpreadsheet className="w-3.5 h-3.5 text-safe" />
            Export CSV
          </button>
          <button
            onClick={exportJson}
            className="inline-flex items-center gap-1.5 px-2.5 py-1.5 rounded bg-charcoal border border-line hover:border-agent/60 text-xs text-ink cursor-pointer"
          >
            <Download className="w-3.5 h-3.5 text-agent" />
            Export JSON Report
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="bg-panel border border-line rounded-lg p-3">
          <div className="flex items-center justify-between mb-1">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Burned Area (km²)
            </h3>
            <span className="text-xs text-fire font-semibold tabular-nums">
              {simState.metrics.burned_km2.toFixed(2)} km²
            </span>
          </div>
          <PlotlyChart
            className="w-full h-48"
            data={[
              {
                x: xHours.length ? xHours : [0],
                y: burnedKm2.length ? burnedKm2 : [simState.metrics.burned_km2],
                type: 'scatter',
                mode: 'lines',
                fill: 'tozeroy',
                fillcolor: 'rgba(244,119,56,0.14)',
                line: { color: '#F47738', width: 2.2 },
                name: 'Burned (km²)',
              },
            ]}
            layout={{
              xaxis: { title: 'Time (h)', gridcolor: '#273549', zeroline: false },
              yaxis: { title: 'km²', gridcolor: '#273549', zeroline: false },
              margin: { l: 42, r: 12, t: 10, b: 34 },
            }}
          />
        </div>

        <div className="bg-panel border border-line rounded-lg p-3">
          <div className="flex items-center justify-between mb-1">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Active Burning Cells
            </h3>
            <span className="text-xs text-ember font-semibold tabular-nums">
              {simState.metrics.burning_cells} cells
            </span>
          </div>
          <PlotlyChart
            className="w-full h-48"
            data={[
              {
                x: xHours.length ? xHours : [0],
                y: burningCells.length ? burningCells : [simState.metrics.burning_cells],
                type: 'scatter',
                mode: 'lines',
                fill: 'tozeroy',
                fillcolor: 'rgba(32,197,232,0.14)',
                line: { color: '#20C5E8', width: 2.2 },
                name: 'Burning',
              },
            ]}
            layout={{
              xaxis: { title: 'Time (h)', gridcolor: '#273549', zeroline: false },
              yaxis: { title: 'Cells', gridcolor: '#273549', zeroline: false },
              margin: { l: 42, r: 12, t: 10, b: 34 },
            }}
          />
        </div>

        <div className="bg-panel border border-line rounded-lg p-3">
          <div className="flex items-center justify-between mb-1">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Predicted Risk Distribution
            </h3>
            <span className="text-[11px] text-purple-300 tabular-nums">
              mean {rd.mean.toFixed(2)}
            </span>
          </div>
          <PlotlyChart
            className="w-full h-48"
            data={[
              {
                x: ['Low', 'Moderate', 'High', 'Critical'],
                y: [rd.low.count, rd.moderate.count, rd.high.count, rd.critical.count],
                type: 'bar',
                marker: {
                  color: ['#246BCE', '#E9AC45', '#9675E8', '#F47738'],
                },
                text: [
                  `${rd.low.pct}%`,
                  `${rd.moderate.pct}%`,
                  `${rd.high.pct}%`,
                  `${rd.critical.pct}%`,
                ],
                textposition: 'auto',
              },
            ]}
            layout={{
              xaxis: { gridcolor: '#222a32' },
              yaxis: { title: 'Cells', gridcolor: '#222a32' },
              margin: { l: 44, r: 12, t: 10, b: 30 },
            }}
          />
        </div>
      </div>

      {/* Fleet telemetry & AI model audit */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <div className="lg:col-span-2 bg-panel border border-line rounded-lg p-3 overflow-x-auto">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Autonomous Fleet Telemetry ({simState.metrics.completed_assignments ?? 0} completed tasks)
            </h3>
            <span className="text-[10px] text-amber-300/85">
              Simplified straight-line grid movement (not road-constrained)
            </span>
          </div>
          <table className="w-full text-xs">
            <thead>
              <tr className="text-muted border-b border-line">
                <th className="text-left py-1.5 pr-2 font-medium">Unit</th>
                <th className="text-left py-1.5 px-2 font-medium">Grid / Geo Pos</th>
                <th className="text-left py-1.5 px-2 font-medium">Status</th>
                <th className="text-right py-1.5 px-2 font-medium">Capacity</th>
                <th className="text-right py-1.5 px-2 font-medium">CD</th>
                <th className="text-right py-1.5 px-2 font-medium">Travel (km)</th>
                <th className="text-right py-1.5 pl-2 font-medium">Impact / Tasks</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {simState.units.map((u) => (
                <tr key={u.id} className="border-b border-line/60 last:border-0">
                  <td className="py-1.5 pr-2 font-medium text-ink flex items-center gap-1.5">
                    <span className="inline-block w-2 h-2 rounded-full bg-agent" />
                    {u.name}
                  </td>
                  <td className="py-1.5 px-2 text-muted">
                    ({u.y}, {u.x}){u.lat !== undefined ? ` · ${u.lat.toFixed(3)}°N` : ''}
                  </td>
                  <td className="py-1.5 px-2">
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-medium uppercase ${
                        u.status === 'operating' || u.acted
                          ? 'bg-sky-500/20 text-sky-300'
                          : u.status === 'travelling'
                            ? 'bg-cyan-500/15 text-cyan-300'
                            : u.status === 'assigned'
                              ? 'bg-amber-500/15 text-amber-300'
                              : u.status === 'unavailable'
                                ? 'bg-slate-700/60 text-slate-400'
                                : 'bg-emerald-500/15 text-emerald-300'
                      }`}
                    >
                      {u.status ?? (u.acted ? 'operating' : u.mode)}
                    </span>
                  </td>
                  <td className="py-1.5 px-2 text-right">
                    {u.charges}/{u.capacity}
                  </td>
                  <td className="py-1.5 px-2 text-right text-muted">{u.cooldown}</td>
                  <td className="py-1.5 px-2 text-right">{u.distance_km.toFixed(1)}</td>
                  <td className="py-1.5 pl-2 text-right text-muted">
                    {u.kind === 'crew' ? `${u.lines_cleared} brk` : `${u.cells_extinguished} ext`} · {u.completed_tasks ?? u.charges_used} tasks
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        <div className="bg-panel border border-line rounded-lg p-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2">
            AI Risk Engine Transparency
          </h3>
          <p className="text-xs text-ink mb-2">
            <span className="text-purple-300 font-medium">{staticData.model_info.model_label}</span>
          </p>
          {report.hgb ? (
            <div className="grid grid-cols-2 gap-2 text-xs tabular-nums mb-2">
              <div className="bg-charcoal border border-line rounded p-2">
                <div className="text-muted text-[10px] uppercase">ROC-AUC (CV)</div>
                <div className="text-base font-semibold text-ink">{report.hgb.roc_auc}</div>
              </div>
              <div className="bg-charcoal border border-line rounded p-2">
                <div className="text-muted text-[10px] uppercase">PR-AUC (CV)</div>
                <div className="text-base font-semibold text-ink">
                  {report.hgb.pr_auc}{' '}
                  <span className="text-[10px] text-muted">vs {report.base_rate_pr_auc}</span>
                </div>
              </div>
            </div>
          ) : null}
          {report.feature_importance ? (
            <div className="space-y-1">
              <div className="text-[10px] uppercase text-muted">Top Risk Drivers</div>
              {Object.entries(report.feature_importance)
                .slice(0, 4)
                .map(([k, v]) => (
                  <div key={k} className="flex items-center justify-between text-[11px] tabular-nums">
                    <span className="text-muted">{k}</span>
                    <span className="text-purple-300">{v.toFixed(4)}</span>
                  </div>
                ))}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  )
}
