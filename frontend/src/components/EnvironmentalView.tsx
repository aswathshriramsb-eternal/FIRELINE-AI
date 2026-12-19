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
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  const load = async () => {
    setLoading(true)
    setError(null)
    try {
      const res = (await api.getModel06Fuel()) as unknown as FuelConditionPayload
      setFuelData(res)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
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
            <NexusBadge tone="amber">
              {fuelData?.sentinel2_status?.local_scene_present ? 'SENTINEL-2 PRESENT' : 'SENTINEL-2 OFFLINE PROXY'}
            </NexusBadge>
          </>
        }
        actions={
          <NexusButton variant="secondary" onClick={() => void load()}>
            <RefreshCw className="w-3.5 h-3.5" />
            Refresh Fuel Index
          </NexusButton>
        }
      />

      {error && (
        <div className="p-3 rounded-md bg-red-950/60 border border-red-800 text-xs text-red-200">{error}</div>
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
          <div className="text-lg font-semibold text-agent">
            {simState.weather.speed_ms.toFixed(1)} m/s · {simState.weather.temp_c.toFixed(1)}°C
          </div>
          <div className="text-[10px] text-muted">
            Bearing {Math.round(simState.weather.to_deg)}° · RH {Math.round(simState.weather.humidity_pct)}%
          </div>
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
                marker: { color: ['#273549', '#246BCE', '#E9AC45', '#20C5E8', '#F47738'] },
              },
            ]}
            layout={{
              xaxis: { gridcolor: '#273549' },
              yaxis: { title: 'Cells', gridcolor: '#273549' },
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
