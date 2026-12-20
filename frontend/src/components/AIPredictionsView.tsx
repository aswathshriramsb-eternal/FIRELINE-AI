import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, BrainCircuit, Loader2, Play, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'
import type {
  HindcastCompareResponse,
  PredictionEvaluationReport,
  PredictionPayload,
} from '../types'
import { PlotlyChart } from './PlotlyChart'

interface AIPredictionsViewProps {
  prediction: PredictionPayload | null
  horizon: number
  onHorizonChange: (h: number) => void
}

interface TopRiskCell {
  row: number
  col: number
  risk_score: number
  risk_category: string
  uncertainty: number
  top_factors: Array<{ feature: string; contribution: number }>
}

export function AIPredictionsView({
  prediction,
  horizon,
  onHorizonChange,
}: AIPredictionsViewProps) {
  const [evalReport, setEvalReport] = useState<PredictionEvaluationReport | null>(null)
  const [loadingEval, setLoadingEval] = useState(false)
  const [m01Pred, setM01Pred] = useState<Record<string, unknown> | null>(null)
  const [m02Pred, setM02Pred] = useState<Record<string, unknown> | null>(null)
  const [m03Beh, setM03Beh] = useState<Record<string, unknown> | null>(null)
  const [hindcast, setHindcast] = useState<HindcastCompareResponse | null>(null)
  const [loadingHindcast, setLoadingHindcast] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const overlapCanvasRef = useRef<HTMLCanvasElement | null>(null)
  const forecastCanvasRef = useRef<HTMLCanvasElement | null>(null)

  useEffect(() => {
    let active = true
    setLoadingEval(true)
    Promise.all([
      api.getPredictionEval('nominal'),
      api.getModel01Predict(),
      api.getModel02Forecast(horizon * 10, 6),
      api.getModel03Behaviour(),
    ])
      .then(([ev, m1, m2, m3]) => {
        if (!active) return
        setEvalReport(ev)
        setM01Pred(m1)
        setM02Pred(m2)
        setM03Beh(m3)
      })
      .catch((e) => {
        if (!active) return
        setError(String(e))
      })
      .finally(() => {
        if (active) setLoadingEval(false)
      })
    return () => {
      active = false
    }
  }, [horizon])

  const runHindcast = async () => {
    setError(null)
    setLoadingHindcast(true)
    try {
      const res = await api.compareForecastVsActual(horizon, 8)
      setHindcast(res)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoadingHindcast(false)
    }
  }

  // Draw crisp 64x64 Model 02 Spread Probability Map whenever horizon / forecast updates
  useEffect(() => {
    const cv = forecastCanvasRef.current
    const grid = m02Pred?.probability_grid as number[][] | undefined
    if (!cv || !grid || grid.length === 0) return
    const ctx = cv.getContext('2d')
    if (!ctx) return
    const n = grid.length
    const k = cv.width / n
    ctx.fillStyle = '#101820'
    ctx.fillRect(0, 0, cv.width, cv.height)
    for (let y = 0; y < n; y++) {
      const row = grid[y]
      for (let x = 0; x < n; x++) {
        const p = row[x] ?? 0
        if (p >= 0.65) ctx.fillStyle = '#D95757'
        else if (p >= 0.35) ctx.fillStyle = '#E58A42'
        else if (p >= 0.12) ctx.fillStyle = '#D5E2EC'
        else if (p > 0.02) ctx.fillStyle = 'rgba(54, 119, 184, 0.55)'
        else continue
        ctx.fillRect(x * k, y * k, k, k)
      }
    }
  }, [m02Pred])

  // Draw crisp 64x64 Predicted vs Actual overlap map
  useEffect(() => {
    const cv = overlapCanvasRef.current
    if (!cv || !hindcast) return
    const ctx = cv.getContext('2d')
    if (!ctx) return
    const n = 64
    const k = cv.width / n
    ctx.fillStyle = '#101820'
    ctx.fillRect(0, 0, cv.width, cv.height)
    for (let y = 0; y < n; y++) {
      for (let x = 0; x < n; x++) {
        const i = y * n + x
        const code = hindcast.overlap_grid[i]
        if (code === 1) ctx.fillStyle = '#3677B8' // True Positive (predicted & actual)
        else if (code === 2) ctx.fillStyle = '#E58A42' // False Alarm (predicted only)
        else if (code === 3) ctx.fillStyle = '#D95757' // Missed (actual only)
        else continue
        ctx.fillRect(x * k, y * k, k, k)
      }
    }
  }, [hindcast])

  const ignCv = evalReport?.ignition_cv_report

  return (
    <div className="space-y-4">
      <NexusPageHeader
        title="AI Wildfire Risk & Spread Intelligence"
        description="Predictions remain strictly separated from active cellular automata fire states. Metrics and feature contributions are computed live without fabricated scores."
        icon={<BrainCircuit className="w-4 h-4 text-risk" />}
        badges={
          <>
            <NexusBadge tone="violet">MODELS 01–02 & 04</NexusBadge>
            <NexusBadge tone="cyan">HORIZON {horizon * 10} MIN</NexusBadge>
          </>
        }
        actions={
          <div className="flex items-center gap-1.5 text-xs">
            <span className="text-muted mr-1">Horizon:</span>
            {[3, 6, 12, 18].map((h) => (
              <button
                key={h}
                onClick={() => onHorizonChange(h)}
                className={`px-2.5 py-1 rounded border cursor-pointer tabular-nums transition-colors ${
                  horizon === h
                    ? 'bg-electric border-electric text-white font-semibold'
                    : 'bg-charcoal border-line text-muted hover:text-ink'
                }`}
              >
                {h * 10}m
              </button>
            ))}
          </div>
        }
      />

      {error && (
        <div className="bg-critical/15 border border-critical/45 text-critical rounded-lg px-3 py-2 text-xs">
          {error}
        </div>
      )}

      {/* Live Saved-Artefact Inference Summary (Model 01 & Model 02) */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <NexusCard className="p-3.5 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Model 01 · Live Loaded ML Inference
            </h3>
            <div className="flex items-center gap-1.5">
              <NexusBadge tone={m01Pred?.artifact_loaded ? 'cyan' : 'amber'}>
                {m01Pred?.artifact_loaded ? `LOADED v${String(m01Pred.model_version ?? '1.1.0')}` : 'LOADING'}
              </NexusBadge>
              <NexusBadge tone="amber">
                {String(m01Pred?.data_quality ?? 'synthetic_transfer')}
              </NexusBadge>
            </div>
          </div>
          {m01Pred ? (
            <>
              <div className="text-[11px] text-muted flex flex-wrap justify-between gap-1 tabular-nums">
                <span>Active model: <strong className="text-ink">{String(m01Pred.selected_model)}</strong></span>
                <span>{String(m01Pred.prediction_timestamp ?? '').slice(0, 19).replace('T', ' ')} UTC</span>
              </div>
              <div className="divide-y divide-line/60 text-xs tabular-nums">
                {((m01Pred.top_high_risk_cells as TopRiskCell[] | undefined) ?? []).slice(0, 4).map((cell) => (
                  <div key={`${cell.row}-${cell.col}`} className="py-1.5 flex items-center justify-between gap-2">
                    <div>
                      <span className="font-mono text-ink">Cell ({cell.row}, {cell.col})</span>
                      <div className="text-[10px] text-muted">
                        Drivers: {cell.top_factors.map((f) => `${f.feature} (${f.contribution >= 0 ? '+' : ''}${f.contribution.toFixed(3)})`).join(', ')}
                      </div>
                    </div>
                    <NexusBadge tone={cell.risk_category === 'critical' || cell.risk_category === 'high' ? 'orange' : 'violet'}>
                      {cell.risk_score.toFixed(2)} ± {cell.uncertainty.toFixed(2)}
                    </NexusBadge>
                  </div>
                ))}
              </div>
            </>
          ) : (
            <p className="text-xs text-muted">Running live inference via /api/model01/predict...</p>
          )}
        </NexusCard>

        <NexusCard className="p-3.5 space-y-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Model 02 · Hybrid Physics + ML Forecast ({horizon * 10} min)
            </h3>
            <div className="flex items-center gap-1.5">
              {loadingEval && <Loader2 className="w-3.5 h-3.5 animate-spin text-agent" />}
              <NexusBadge tone={m02Pred?.artifact_loaded ? 'cyan' : 'amber'}>
                {m02Pred?.artifact_loaded ? `LOADED v${String(m02Pred.model_version ?? '1.1.0')}` : 'LOADING'}
              </NexusBadge>
            </div>
          </div>
          {m02Pred ? (
            <div className="flex flex-col sm:flex-row gap-3 items-start">
              <div className="shrink-0">
                <canvas
                  ref={forecastCanvasRef}
                  width={128}
                  height={128}
                  className="rounded border border-line bg-obsidian block"
                  aria-label="Model 02 spread probability forecast map"
                />
                <div className="text-[10px] text-muted mt-1 text-center">64×64 Spread Prob.</div>
              </div>
              <div className="flex-1 space-y-2 w-full">
                <div className="grid grid-cols-3 gap-2 tabular-nums text-xs">
                  <div className="bg-charcoal border border-line rounded p-2">
                    <div className="text-[10px] text-muted">Pred. Area</div>
                    <div className="text-sm font-semibold text-fire">{String(m02Pred.estimated_affected_ha ?? 0)} ha</div>
                  </div>
                  <div className="bg-charcoal border border-line rounded p-2">
                    <div className="text-[10px] text-muted">Perimeter</div>
                    <div className="text-sm font-semibold text-agent">{String(m02Pred.predicted_perimeter_m ?? 0)} m</div>
                  </div>
                  <div className="bg-charcoal border border-line rounded p-2">
                    <div className="text-[10px] text-muted">Direction</div>
                    <div className="text-sm font-semibold text-ink">
                      {m02Pred.predicted_spread_direction_deg !== null && m02Pred.predicted_spread_direction_deg !== undefined
                        ? `${String(m02Pred.predicted_spread_direction_deg)}°`
                        : 'Standby'}
                    </div>
                  </div>
                </div>
                <p className="text-[11px] text-muted">
                  {String(m02Pred.note ?? '')} Switching <strong>Horizon (30m–180m)</strong> updates this forecast map &amp; Module 2 Hindcast; calm weather (0.4 m/s) shows slower spread until wind/steps increase.
                </p>
              </div>
            </div>
          ) : (
            <p className="text-xs text-muted">Running hybrid physics+ML forecast via /api/model02/forecast...</p>
          )}
        </NexusCard>
      </div>

      {/* Model 03 Physics Behaviour & Intensity Summary */}
      <NexusCard className="p-3.5 space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
            Model 03 · Physics Fire Behaviour &amp; Byram (1959) Intensity
          </h3>
          <NexusBadge tone="blue">SEMI-EMPIRICAL PHYSICS (NON-ML)</NexusBadge>
        </div>
        {m03Beh?.summary ? (
          <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 tabular-nums text-xs">
            {[
              ['Mean / Max ROS', `${String((m03Beh.summary as Record<string, unknown>).mean_ros_m_min)} / ${String((m03Beh.summary as Record<string, unknown>).max_ros_m_min)} m/min`],
              ['Max Intensity', `${String((m03Beh.summary as Record<string, unknown>).max_fireline_intensity_kw_m)} kW/m`],
              ['Active Mean Int.', `${String((m03Beh.summary as Record<string, unknown>).active_burning_mean_kw_m)} kW/m`],
              ['Max Flame Length', `${String((m03Beh.summary as Record<string, unknown>).max_flame_length_m)} m`],
              ['Mean Fuel Consumed', `${String((m03Beh.summary as Record<string, unknown>).mean_fuel_consumed_t_ha)} t/ha`],
            ].map(([lbl, val]) => (
              <div key={lbl} className="bg-charcoal border border-line rounded p-2">
                <div className="text-[10px] text-muted">{lbl}</div>
                <div className="text-sm font-semibold text-ink mt-0.5">{val}</div>
              </div>
            ))}
          </div>
        ) : (
          <p className="text-xs text-muted">Computing Byram fireline intensity &amp; ROS...</p>
        )}
      </NexusCard>

      {/* Ranked Vulnerable Regions */}
      <div className="bg-panel border border-line rounded-lg p-3 overflow-x-auto">
        <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
            <ShieldAlert className="w-3.5 h-3.5 text-rose-400" />
            Ranked Vulnerable Regions (Demonstration Assets)
          </h3>
          <span className="text-[10px] text-amber-300/90">
            {prediction?.assets_note ?? 'Demo asset polygons'}
          </span>
        </div>
        <table className="w-full text-xs tabular-nums">
          <thead>
            <tr className="border-b border-line text-muted">
              <th className="text-left py-1.5 pr-2">Rank / Region</th>
              <th className="text-left py-1.5 px-2">Type</th>
              <th className="text-left py-1.5 px-2">Threat</th>
              <th className="text-right py-1.5 px-2">Exposure</th>
              <th className="text-right py-1.5 px-2">Forecast Max</th>
              <th className="text-right py-1.5 px-2">Dist. Fire</th>
              <th className="text-left py-1.5 pl-2">Explanation</th>
            </tr>
          </thead>
          <tbody>
            {(prediction?.vulnerable_regions ?? []).slice(0, 15).map((r, idx) => (
              <tr key={r.region_id} className="border-b border-line/60 last:border-0">
                <td className="py-1.5 pr-2 text-ink font-medium">
                  #{idx + 1} {r.name}{' '}
                  <span className="text-[10px] text-muted">({r.centroid[0]},{r.centroid[1]})</span>
                </td>
                <td className="py-1.5 px-2 text-muted capitalize">{r.asset_type.replace('_', ' ')}</td>
                <td className="py-1.5 px-2">
                  <span
                    className={`px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase ${
                      r.threat_level === 'critical'
                        ? 'bg-fire/20 text-fire'
                        : r.threat_level === 'high'
                          ? 'bg-fire/15 text-fire'
                          : r.threat_level === 'moderate'
                            ? 'bg-depot/15 text-depot'
                            : 'bg-agent/15 text-agent'
                    }`}
                  >
                    {r.threat_level}
                  </span>
                </td>
                <td className="py-1.5 px-2 text-right font-semibold">{r.exposure_score.toFixed(2)}</td>
                <td className="py-1.5 px-2 text-right text-agent">
                  {Math.round(r.forecast_exposure_max * 100)}%
                </td>
                <td className="py-1.5 px-2 text-right text-muted">
                  {r.nearest_fire_km !== null ? `${r.nearest_fire_km.toFixed(2)} km` : '—'}
                </td>
                <td className="py-1.5 pl-2 text-muted">{r.explanation}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Ignition Model Spatial-Block CV Evaluation */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-panel border border-line rounded-lg p-3 overflow-x-auto">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Module 1: Ignition Model Evaluation (4-Fold Spatial-Block CV)
            </h3>
            {loadingEval && <Loader2 className="w-3.5 h-3.5 animate-spin text-muted" />}
          </div>
          {ignCv?.models ? (
            <>
              <p className="text-[11px] text-muted mb-2">
                {ignCv.validation_scheme} · <span className="text-amber-300/90">{ignCv.data_source}</span> · {ignCv.positives}/{ignCv.samples_flammable} positives (base rate {ignCv.base_rate})
              </p>
              <table className="w-full text-xs tabular-nums">
                <thead>
                  <tr className="border-b border-line text-muted">
                    <th className="text-left py-1.5">Model</th>
                    <th className="text-right py-1.5">ROC-AUC</th>
                    <th className="text-right py-1.5">PR-AUC</th>
                    <th className="text-right py-1.5">Prec.</th>
                    <th className="text-right py-1.5">Recall</th>
                    <th className="text-right py-1.5">F1</th>
                    <th className="text-right py-1.5">Brier</th>
                  </tr>
                </thead>
                <tbody>
                  {Object.entries(ignCv.models).map(([name, m]) => (
                    <tr key={name} className="border-b border-line/60 last:border-0">
                      <td className="py-1.5 text-ink font-medium capitalize">{name.replace(/_/g, ' ')}</td>
                      <td className="py-1.5 text-right">{m.roc_auc}</td>
                      <td className="py-1.5 text-right">{m.pr_auc}</td>
                      <td className="py-1.5 text-right">{m.precision}</td>
                      <td className="py-1.5 text-right">{m.recall}</td>
                      <td className="py-1.5 text-right">{m.f1}</td>
                      <td className="py-1.5 text-right text-muted">{m.brier}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <div className="mt-2 pt-2 border-t border-line/60 space-y-1 text-[10px] text-muted flex flex-col">
                {(ignCv.limitations ?? []).map((l, idx) => (
                  <span key={idx} className="inline-flex items-start gap-1">
                    <AlertTriangle className="w-3 h-3 text-amber-400 shrink-0 mt-0.5" />
                    {l}
                  </span>
                ))}
              </div>
            </>
          ) : loadingEval ? (
            <p className="text-xs text-muted">Checking spatial-block CV metrics...</p>
          ) : (
            <div className="p-3 rounded bg-depot/10 border border-depot/40 text-xs text-ink space-y-1.5">
              <div className="font-semibold flex items-center gap-1.5 text-depot">
                <AlertTriangle className="w-4 h-4" />
                ML Ignition Training Pending (Real Historical Fire Labels Unavailable)
              </div>
              <p className="text-[11px] text-muted">
                Active dataset uses <strong className="text-ink">transparent heuristic ignition risk scoring</strong> (moisture, fuel load, slope, wind exposure, built-up proximity). No CV metrics are fabricated. Add a NASA FIRMS <code>MAP_KEY</code> CSV to train ML models on real Nilgiris wildfire detections.
              </p>
            </div>
          )}
        </div>

        {/* Permutation Feature Importance */}
        <div className="bg-panel border border-line rounded-lg p-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-1">
            HGB Feature Importance (Spatial-Block CV, ΔROC-AUC)
          </h3>
          {ignCv?.feature_importance_hgb ? (
            <PlotlyChart
              className="w-full h-56"
              data={[
                {
                  type: 'bar',
                  orientation: 'h',
                  y: Object.keys(ignCv.feature_importance_hgb).reverse(),
                  x: Object.values(ignCv.feature_importance_hgb).reverse(),
                  marker: { color: '#3677B8' },
                },
              ]}
              layout={{
                xaxis: { title: 'Mean Δ ROC-AUC', gridcolor: '#2E3E4E', zeroline: true, zerolinecolor: '#475569' },
                yaxis: { automargin: true },
                margin: { l: 120, r: 16, t: 10, b: 36 },
              }}
            />
          ) : (
            <p className="text-xs text-muted py-12 text-center">
              {loadingEval
                ? 'Loading feature importances...'
                : 'Unavailable while running transparent heuristic baseline (no historical ignition labels).'}
            </p>
          )}
        </div>
      </div>

      {/* Predicted vs Actual Hindcast Verification */}
      <div className="bg-panel border border-line rounded-lg p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Module 2: Predicted vs Actual Spread Hindcast ({horizon * 10} min horizon)
            </h3>
            <p className="text-[11px] text-muted">
              Compares persistence-weather Monte Carlo forecast from current state against an independent evolving-weather simulation run.
            </p>
          </div>
          <NexusButton
            variant="primary"
            onClick={() => void runHindcast()}
            disabled={loadingHindcast}
          >
            {loadingHindcast ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Play className="w-3.5 h-3.5" />}
            Compare Predicted vs Actual
          </NexusButton>
        </div>

        {hindcast && (
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 items-center">
            <div className="md:col-span-2 grid grid-cols-2 sm:grid-cols-4 gap-2 tabular-nums text-xs">
              {[
                ['Brier Score', String(hindcast.brier_score)],
                ['IoU / CSI', String(hindcast.iou_csi)],
                ['F1 Score', String(hindcast.f1_score)],
                ['Precision / Recall', `${hindcast.precision} / ${hindcast.recall}`],
                ['TP / FP / FN', `${hindcast.tp} / ${hindcast.fp} / ${hindcast.fn}`],
                ['Actual Burned', `${hindcast.actual_new_burned_cells} cells`],
                ['Pred. (p≥0.5)', `${hindcast.predicted_new_burned_cells_p50} cells`],
                ['Arrival MAE', hindcast.arrival_mae_min !== null ? `${hindcast.arrival_mae_min} min` : '—'],
              ].map(([label, val]) => (
                <div key={label} className="bg-charcoal border border-line rounded p-2.5">
                  <div className="text-[10px] uppercase text-muted">{label}</div>
                  <div className="text-sm font-semibold text-ink mt-0.5">{val}</div>
                </div>
              ))}
            </div>

            <div className="flex flex-col items-center">
              <canvas
                ref={overlapCanvasRef}
                width={256}
                height={256}
                className="w-44 h-44 rounded border border-line"
                style={{ imageRendering: 'pixelated' }}
              />
              <div className="flex gap-3 text-[10px] text-muted mt-1.5">
                <span className="inline-flex items-center gap-1"><i className="w-2 h-2 bg-[#3677B8] inline-block" />TP</span>
                <span className="inline-flex items-center gap-1"><i className="w-2 h-2 bg-[#E58A42] inline-block" />FP</span>
                <span className="inline-flex items-center gap-1"><i className="w-2 h-2 bg-[#D95757] inline-block" />FN</span>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  )
}
