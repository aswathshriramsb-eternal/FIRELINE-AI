import { useEffect, useState } from 'react'
import { AlertTriangle, CloudSun, Database, RefreshCw, Trees } from 'lucide-react'
import { api } from '../api'
import type { SimulationState, StaticForestData } from '../types'
import { PlotlyChart } from './PlotlyChart'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

interface FuelConditionPayload {
  model_id: string
  timestamp_utc: string
  estimation_method: string
  ml_training_status: string
  disclaimer: string
  sentinel2_status: {
    local_scene_present: boolean
    cloud_masked_pct: number
    mean_ndvi: number | null
    mean_ndmi: number | null
  }
  summary: {
    mean_vegetation_condition: number
    mean_fuel_availability: number
    mean_fuel_dryness: number
    high_dryness_cells_gt_0_6: number
    mean_uncertainty: number
    fuel_class_counts: Record<string, number>
  }
}

export function EnvironmentalView({
  simState,
  staticData,
}: {
  simState: SimulationState
  staticData: StaticForestData
}) {
  const [fuelData, setFuelData] = useState<FuelConditionPayload | null>(null)
  const [realtime, setRealtime] = useState<Record<string, unknown> | null>(null)
  const [syncingLive, setSyncingLive] = useState(false)
  const [syncMsg, setSyncMsg] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const [res, rt] = await Promise.all([api.getModel06Fuel(), api.getRealtimeStatus()])
      setFuelData(res as unknown as FuelConditionPayload)
      setRealtime(rt)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }

  const handleSyncRealtime = async () => {
    setSyncingLive(true)
    setError(null)
    try {
      const res = await api.syncRealtimeData()
      setRealtime(res)
      const cw = (res.current_weather as Record<string, unknown> | undefined) ?? {}
      const ca = ((res.current_aqi as Record<string, unknown> | undefined)?.current as Record<string, unknown> | undefined) ?? {}
      setSyncMsg(
        `Synced Open-Meteo Live: ${String(cw.temperature_2m ?? '—')}°C, RH ${String(cw.relative_humidity_2m ?? '—')}%, Wind ${String(cw.wind_speed_10m ?? '—')} m/s, PM2.5 ${String(ca.pm2_5 ?? '—')} µg/m³ (US AQI ${String(ca.us_aqi ?? '—')}).`,
      )
      await load()
    } catch (e) {
      setError(String(e))
    } finally {
      setSyncingLive(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const meta = staticData.geo?.meta
  const elevRange = meta?.elevation_range_m ?? [0, 0]
  const counts = fuelData?.summary?.fuel_class_counts ?? {}

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-4 max-w-7xl w-full mx-auto">
      <NexusPageHeader
        title="Environmental, Terrain & Fuel Intelligence"
        description="Terrain attributes (Copernicus DEM GLO-30), ESA WorldCover 2021 vegetation classes, Open-Meteo atmospheric state, and Model 06 VPD fuel-dryness proxies."
        icon={<Trees className="w-4 h-4 text-agent" />}
        badges={
          <>
            <NexusBadge tone="cyan">MODEL 06</NexusBadge>
            <NexusBadge tone={staticData.geo?.is_real_dem ? 'blue' : 'amber'}>
              {staticData.geo?.is_real_dem ? 'NILGIRIS REAL DEM + WORLDCOVER' : 'SYNTHETIC DEMO'}
            </NexusBadge>
            <NexusBadge tone={fuelData?.sentinel2_status?.local_scene_present ? 'blue' : 'amber'}>
              {fuelData?.sentinel2_status?.local_scene_present ? 'SENTINEL-2 PRESENT' : 'SENTINEL-2 OFFLINE PROXY'}
            </NexusBadge>
          </>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            {Boolean(realtime?.cdse_configured) && (
              <NexusButton
                variant="secondary"
                onClick={async () => {
                  setSyncingLive(true)
                  setError(null)
                  try {
                    const res = await api.syncModel06Sentinel2(45)
                    if (res.synced) {
                      setSyncMsg(
                        `Synced Sentinel-2 L2A (CDSE): NDVI ${String(res.mean_ndvi ?? '—')}, NDMI ${String(res.mean_ndmi ?? '—')} (${String(res.cloud_masked_pct ?? '—')}% masked).`,
                      )
                    } else if (res.error) {
                      setError(String(res.error))
                    }
                    await load()
                  } catch (e) {
                    setError(String(e))
                  } finally {
                    setSyncingLive(false)
                  }
                }}
                disabled={syncingLive}
              >
                <RefreshCw className={`w-3.5 h-3.5 ${syncingLive ? 'animate-spin' : ''}`} />
                Sync Sentinel-2
              </NexusButton>
            )}
            <NexusButton variant="primary" onClick={() => void handleSyncRealtime()} disabled={syncingLive}>
              <RefreshCw className={`w-3.5 h-3.5 ${syncingLive ? 'animate-spin' : ''}`} />
              {syncingLive ? 'Syncing Live...' : 'Sync Real-Time Weather & AQI'}
            </NexusButton>
            <NexusButton variant="secondary" onClick={() => void load()}>
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh Fuel Index
            </NexusButton>
          </div>
        }
      />

      {syncMsg && (
        <div className="px-3.5 py-2 rounded-md bg-agent/10 border border-agent/40 text-xs text-agent flex justify-between items-center">
          <span>{syncMsg}</span>
          <button onClick={() => setSyncMsg(null)} className="underline cursor-pointer">Dismiss</button>
        </div>
      )}

      {error && (
        <div className="p-3 rounded-md bg-critical/15 border border-critical/45 text-xs text-critical">{error}</div>
      )}

      {/* Telemetry & Provenance Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 tabular-nums">
        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <Database className="w-3.5 h-3.5 text-electric" /> Elevation Range (DEM)
          </div>
          <div className="text-lg font-semibold text-ink">
            {elevRange[0]}–{elevRange[1]} m
          </div>
          <div className="text-[10px] text-muted">Copernicus DEM GLO-30 → 100 m EPSG:32643</div>
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted flex items-center gap-1.5">
            <CloudSun className="w-3.5 h-3.5 text-agent" /> Live Atmosphere
          </div>
          {(() => {
            const cw = (realtime?.current_weather as Record<string, unknown> | undefined) ?? null
            const sp = cw?.wind_speed_10m !== undefined ? Number(cw.wind_speed_10m) : simState.weather.speed_ms
            const tc = cw?.temperature_2m !== undefined ? Number(cw.temperature_2m) : simState.weather.temp_c
            const rh = cw?.relative_humidity_2m !== undefined ? Number(cw.relative_humidity_2m) : simState.weather.humidity_pct
            const dir = cw?.wind_direction_10m !== undefined ? Number(cw.wind_direction_10m) : simState.weather.to_deg
            const obsTime = cw?.time ? String(cw.time) : 'Cached Step'
            return (
              <>
                <div className="text-lg font-semibold text-agent">
                  {sp.toFixed(1)} m/s · {tc.toFixed(1)}°C
                </div>
                <div className="text-[10px] text-muted">
                  Dir {Math.round(dir)}° · RH {Math.round(rh)}% · {obsTime}
                </div>
              </>
            )
          })()}
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted">Mean Fuel Availability</div>
          <div className="text-lg font-semibold text-fire">
            {fuelData ? fuelData.summary.mean_fuel_availability.toFixed(3) : loading ? '...' : '—'}
          </div>
          <div className="text-[10px] text-muted">
            Veg Condition: {fuelData ? fuelData.summary.mean_vegetation_condition.toFixed(3) : '—'}
          </div>
        </NexusCard>

        <NexusCard className="p-3.5 space-y-1">
          <div className="text-[11px] text-muted">Relative Fuel Dryness Proxy</div>
          <div className="text-lg font-semibold text-depot">
            {fuelData ? fuelData.summary.mean_fuel_dryness.toFixed(3) : loading ? '...' : '—'}
          </div>
          <div className="text-[10px] text-muted">
            Proxy Uncertainty: {fuelData ? `${Math.round(fuelData.summary.mean_uncertainty * 100)}%` : '—'}
          </div>
        </NexusCard>
      </div>

      {/* Fuel Class Chart + Data Quality Breakdown */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <NexusCard className="lg:col-span-2 p-3.5">
          <div className="flex items-center justify-between mb-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
              Spatial Fuel Classification (4,096 Cells · 100 m Grid)
            </h3>
            <span className="text-[10px] text-agent">{fuelData?.estimation_method ?? 'Loading...'}</span>
          </div>
          <PlotlyChart
            className="w-full h-60"
            data={[
              {
                x: Object.keys(counts).map((k) => k.replace(/_/g, ' ')),
                y: Object.values(counts),
                type: 'bar',
                marker: { color: ['#2E3E4E', '#3677B8', '#E58A42', '#D5E2EC', '#D95757'] },
              },
            ]}
            layout={{
              xaxis: { gridcolor: '#2E3E4E' },
              yaxis: { title: 'Cells', gridcolor: '#2E3E4E' },
              margin: { l: 48, r: 16, t: 10, b: 48 },
            }}
          />
        </NexusCard>

        <NexusCard className="p-4 space-y-3 text-xs">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
            Measurement vs Proxy Governance
          </h3>
          <div className="space-y-2">
            <div className="p-2.5 rounded bg-charcoal border border-line">
              <div className="font-semibold text-agent">Remotely Sensed (Cached Offline)</div>
              <p className="text-[11px] text-muted mt-0.5">
                Copernicus DEM 30 m elevation/slope &amp; ESA WorldCover 2021 10 m land cover.
              </p>
            </div>
            <div className="p-2.5 rounded bg-charcoal border border-line">
              <div className="font-semibold text-ink">Modelled / Proxy Indicators</div>
              <p className="text-[11px] text-muted mt-0.5">
                {fuelData?.ml_training_status ?? 'VPD & RH-based fuel dryness proxy (no field LFMC samples).'}
              </p>
            </div>
            <div className="p-2.5 rounded bg-depot/10 border border-depot/40 flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-depot shrink-0 mt-0.5" />
              <p className="text-[11px] text-ink leading-relaxed">
                {fuelData?.disclaimer ?? 'NDVI/NDMI and VPD are relative dryness indicators, not direct measurements of dead-fuel moisture.'}
              </p>
            </div>
          </div>
        </NexusCard>
      </div>
    </div>
  )
}
