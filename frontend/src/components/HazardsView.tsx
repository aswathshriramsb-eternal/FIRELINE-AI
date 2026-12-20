import { useEffect, useState } from 'react'
import { AlertTriangle, CloudFog, RefreshCw, Route, Sprout } from 'lucide-react'
import { api } from '../api'
import { PlotlyChart } from './PlotlyChart'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

type HazardSubTab = 'smoke' | 'routes' | 'postfire'

export function HazardsView() {
  const [subTab, setSubTab] = useState<HazardSubTab>('smoke')
  const [smoke, setSmoke] = useState<Record<string, unknown> | null>(null)
  const [routes, setRoutes] = useState<Record<string, unknown> | null>(null)
  const [postfire, setPostfire] = useState<Record<string, unknown> | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const refreshAll = async () => {
    setLoading(true)
    setError(null)
    try {
      const [s, r, p] = await Promise.all([
        api.getModel07Smoke(),
        api.getModel09Routes(),
        api.getModel12Postfire(),
      ])
      setSmoke(s)
      setRoutes(r)
      setPostfire(p)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void refreshAll()
  }, [])

  const affectedRoads = (routes?.affected_road_segments as Array<Record<string, unknown>> | undefined) ?? []
  const exposedSettlements = (smoke?.exposed_mapped_areas as Array<Record<string, unknown>> | undefined) ?? []
  const postfireSummary = (postfire?.summary as Record<string, unknown> | undefined) ?? {}
  const severityDist = (postfireSummary.severity_distribution as Record<string, number> | undefined) ?? {}

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-4 max-w-7xl w-full mx-auto">
      <NexusPageHeader
        title="Smoke Plume, Evacuation Route Risk & Ecological Recovery"
        description="Integrated downstream impact planning modules: Model 07 simplified Gaussian smoke plume, Model 09 OSM road exposure analysis, and Model 12 post-fire USGS dNBR recovery proxy."
        icon={<CloudFog className="w-4 h-4 text-agent" />}
        badges={
          <>
            <NexusBadge tone="amber">PLANNING & RESEARCH SUPPORT ONLY</NexusBadge>
            <NexusBadge tone="violet">MODELS 07 · 09 · 12</NexusBadge>
          </>
        }
        actions={
          <div className="flex items-center gap-2">
            <div className="flex items-center bg-charcoal border border-line rounded-md p-0.5 text-xs">
              {[
                { id: 'smoke' as const, label: 'Smoke & AQI', icon: CloudFog },
                { id: 'routes' as const, label: 'Evacuation Risk', icon: Route },
                { id: 'postfire' as const, label: 'Post-Fire dNBR', icon: Sprout },
              ].map(({ id, label, icon: Icon }) => (
                <button
                  key={id}
                  onClick={() => setSubTab(id)}
                  className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded cursor-pointer transition-colors ${
                    subTab === id ? 'bg-electric text-white font-medium' : 'text-muted hover:text-ink'
                  }`}
                >
                  <Icon className="w-3.5 h-3.5" />
                  {label}
                </button>
              ))}
            </div>
            <NexusButton
              variant="primary"
              onClick={async () => {
                await api.syncRealtimeData()
                await refreshAll()
              }}
            >
              Sync Live AQI
            </NexusButton>
            <NexusButton variant="secondary" onClick={() => void refreshAll()}>
              <RefreshCw className="w-3.5 h-3.5" />
            </NexusButton>
          </div>
        }
      />

      {error && (
        <div className="p-3 rounded-md bg-critical/15 border border-critical/45 text-xs text-critical">{error}</div>
      )}

      {loading ? (
        <NexusCard className="p-6 text-xs text-muted">Loading Models 07, 09, and 12 assessments...</NexusCard>
      ) : subTab === 'smoke' && smoke ? (
        <div className="space-y-4">
          <div className="p-3 rounded-lg bg-depot/10 border border-depot/40 text-xs text-ink flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-depot shrink-0" />
            <span>{String(smoke.disclaimer)}</span>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 tabular-nums">
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Plume Exposure Area</div>
              <div className="text-lg font-semibold text-agent">{String(smoke.exposed_area_ha)} ha</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Plume Bearing / Wind</div>
              <div className="text-lg font-semibold text-ink">{String(smoke.smoke_movement_direction_deg)}° · {String(smoke.wind_speed_ms)} m/s</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Active Fire Sources</div>
              <div className="text-lg font-semibold text-fire">{String(smoke.active_fire_sources)}</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Live Open-Meteo AQI / PBLH</div>
              {smoke.baseline_air_quality ? (
                <div className="text-xs font-semibold text-agent mt-1">
                  PM2.5 {String((smoke.baseline_air_quality as Record<string, unknown>).pm2_5_ug_m3 ?? '—')} µg/m³ · US AQI{' '}
                  {String((smoke.baseline_air_quality as Record<string, unknown>).us_aqi ?? '—')}
                  <div className="text-[10px] text-muted font-normal">
                    PBLH {String((smoke.baseline_air_quality as Record<string, unknown>).boundary_layer_height_m ?? '—')} m
                  </div>
                </div>
              ) : (
                <div className="text-sm font-semibold text-ink mt-1">{String(smoke.stability_proxy)}</div>
              )}
            </NexusCard>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <NexusCard className="overflow-hidden">
              <div className="px-4 py-2.5 border-b border-line bg-charcoal/60 text-xs font-semibold text-ink">
                Exposed OSM Settlements & Areas ({exposedSettlements.length})
              </div>
              {exposedSettlements.length === 0 ? (
                <div className="p-4 text-xs text-muted">No mapped OSM settlements within current plume contour.</div>
              ) : (
                <table className="w-full text-xs tabular-nums">
                  <thead className="border-b border-line text-muted">
                    <tr>
                      <th className="text-left py-2 px-3">Settlement / Area</th>
                      <th className="text-left py-2 px-2">Cell</th>
                      <th className="text-right py-2 px-2">Rel. Conc.</th>
                      <th className="text-right py-2 px-3">Uncertainty</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line/60">
                    {exposedSettlements.map((a, idx) => (
                      <tr key={idx}>
                        <td className="py-2 px-3 font-medium text-ink">{String(a.name)}</td>
                        <td className="py-2 px-2 font-mono text-muted">({String(a.row)}, {String(a.col)})</td>
                        <td className="py-2 px-2 text-right text-fire font-semibold">{String(a.relative_smoke_concentration)}</td>
                        <td className="py-2 px-3 text-right text-muted">{String(a.uncertainty)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </NexusCard>

            <NexusCard className="p-4 space-y-2 text-xs">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
                Documented Missing Atmospheric Variables
              </h3>
              <ul className="space-y-1.5 text-[11px] text-muted list-disc pl-4">
                {((smoke.missing_atmospheric_inputs as string[] | undefined) ?? []).map((item, i) => (
                  <li key={i}>{item}</li>
                ))}
              </ul>
            </NexusCard>
          </div>
        </div>
      ) : subTab === 'routes' && routes ? (
        <div className="space-y-4">
          <div className="p-3 rounded-lg bg-fire/10 border border-fire/40 text-xs text-ink flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-fire shrink-0" />
            <span>{String(routes.disclaimer)}</span>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-3 tabular-nums">
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">OSM Study Segments</div>
              <div className="text-lg font-semibold text-ink">{String(routes.total_study_segments)}</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Exposed Segments</div>
              <div className="text-lg font-semibold text-fire">{String(routes.affected_segments_count)}</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Route Data Completeness</div>
              <div className="text-lg font-semibold text-agent">{Math.round(Number(routes.route_data_completeness ?? 0) * 100)}%</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Uncertainty Indicator</div>
              <div className="text-lg font-semibold text-depot">{String(routes.uncertainty_indicator)}</div>
            </NexusCard>
          </div>

          <NexusCard className="overflow-hidden">
            <div className="px-4 py-2.5 border-b border-line bg-charcoal/60 text-xs font-semibold text-ink">
              Potentially Exposed Road Segments (OpenStreetMap)
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs tabular-nums">
                <thead className="border-b border-line text-muted">
                  <tr>
                    <th className="text-left py-2 px-3">Road Name</th>
                    <th className="text-left py-2 px-2">Class</th>
                    <th className="text-right py-2 px-2">Length</th>
                    <th className="text-right py-2 px-2">Dist. Fire</th>
                    <th className="text-right py-2 px-2">Max Exp.</th>
                    <th className="text-left py-2 px-3">Assessment</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line/60">
                  {affectedRoads.map((rd) => (
                    <tr key={String(rd.osm_id)} className="hover:bg-charcoal/50">
                      <td className="py-2 px-3 font-medium text-ink">{String(rd.name)}</td>
                      <td className="py-2 px-2 text-muted">{String(rd.highway_class)}</td>
                      <td className="py-2 px-2 text-right">{String(rd.length_km)} km</td>
                      <td className="py-2 px-2 text-right">{String(rd.min_distance_to_predicted_fire_m)} m</td>
                      <td className="py-2 px-2 text-right text-fire font-semibold">{String(rd.max_exposure)}</td>
                      <td className="py-2 px-3">
                        <NexusBadge tone={String(rd.exposure_category).includes('HIGH') ? 'orange' : 'amber'}>
                          {String(rd.exposure_category)}
                        </NexusBadge>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </NexusCard>
        </div>
      ) : postfire ? (
        <div className="space-y-4">
          <div className="p-3 rounded-lg bg-depot/10 border border-depot/40 text-xs text-ink flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-depot shrink-0" />
            <span>{String(postfire.disclaimer)}</span>
          </div>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-3 tabular-nums">
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Simulated Burned Area</div>
              <div className="text-lg font-semibold text-fire">{String(postfireSummary.affected_area_ha ?? 0)} ha</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Mean USGS dNBR Proxy</div>
              <div className="text-lg font-semibold text-ink">{String(postfireSummary.mean_dnbr_affected ?? 0)}</div>
            </NexusCard>
            <NexusCard className="p-3.5">
              <div className="text-[11px] text-muted">Mean ΔNDVI Proxy</div>
              <div className="text-lg font-semibold text-depot">{String(postfireSummary.mean_delta_ndvi_affected ?? 0)}</div>
            </NexusCard>
          </div>
          <NexusCard className="p-3.5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted mb-2">
              Burn Severity Classification ({String(postfire.data_quality)})
            </h3>
            <PlotlyChart
              className="w-full h-56"
              data={[
                {
                  x: Object.keys(severityDist),
                  y: Object.values(severityDist),
                  type: 'bar',
                  marker: { color: ['#3677B8', '#D5E2EC', '#E58A42', '#D95757', '#8996A3', '#2E3E4E'] },
                },
              ]}
              layout={{
                xaxis: { gridcolor: '#2E3E4E' },
                yaxis: { title: 'Cells', gridcolor: '#2E3E4E' },
                margin: { l: 48, r: 16, t: 10, b: 44 },
              }}
            />
          </NexusCard>
        </div>
      ) : null}
    </div>
  )
}
