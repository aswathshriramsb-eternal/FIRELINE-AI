import { useEffect, useState } from 'react'
import { BookOpen, Database, ExternalLink, Flame, HelpCircle, Layers, RefreshCw, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import type { StaticForestData } from '../types'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

interface DataSourcesViewProps {
  staticData: StaticForestData
  onLoadHackathonDemo: () => void
}

type DocTab = 'datasets' | 'architecture' | 'guide' | 'glossary'

export function DataSourcesView({ staticData, onLoadHackathonDemo }: DataSourcesViewProps) {
  const [docTab, setDocTab] = useState<DocTab>('datasets')
  const [satStatus, setSatStatus] = useState<{ api_key_configured?: boolean; local_csv_present?: boolean; count?: number } | null>(null)
  const [s2Status, setS2Status] = useState<{
    cdse_configured?: boolean
    local_scene_present?: boolean
    mean_ndvi?: number | null
    mean_ndmi?: number | null
    cloud_masked_pct?: number | null
    synced_at_utc?: string
    error?: string
  } | null>(null)
  const [syncingFirms, setSyncingFirms] = useState(false)
  const [syncingS2, setSyncingS2] = useState(false)
  const geo = staticData.geo
  const prov = geo?.meta?.data_provenance ?? {}

  useEffect(() => {
    void api.getSatelliteStatus().then((res) => setSatStatus(res as { api_key_configured?: boolean; local_csv_present?: boolean; count?: number })).catch(() => {})
    void api.getSentinel2Status().then((res) => setS2Status(res as typeof s2Status)).catch(() => {})
  }, [])

  const handleSyncFirms = async () => {
    setSyncingFirms(true)
    try {
      const res = await api.syncModel08Firms(5)
      setSatStatus(res as { api_key_configured?: boolean; local_csv_present?: boolean; count?: number })
    } finally {
      setSyncingFirms(false)
    }
  }

  const handleSyncSentinel2 = async () => {
    setSyncingS2(true)
    try {
      const res = await api.syncModel06Sentinel2(45)
      setS2Status(res as typeof s2Status)
    } finally {
      setSyncingS2(false)
    }
  }

  const firmsKeyActive = Boolean(satStatus?.api_key_configured)
  const firmsCsvPresent = Boolean(satStatus?.local_csv_present)
  const firmsCount = Number(satStatus?.count ?? 0)
  const cdseActive = Boolean(s2Status?.cdse_configured)
  const s2Present = Boolean(s2Status?.local_scene_present)

  const datasets = [
    {
      name: 'Copernicus DEM GLO-30 (DSM)',
      source: 'ESA / Airbus via AWS Open Data',
      kind: 'Actual Source Data',
      res: '30 m (1 arc-sec)',
      status: 'Downloaded & Cached Offline',
      url: 'https://copernicus-dem-30m.s3.amazonaws.com/',
    },
    {
      name: 'ESA WorldCover 2021 v200',
      source: 'European Space Agency',
      kind: 'Actual Source Data',
      res: '10 m (100 px / 100 m cell)',
      status: 'Downloaded & Cached Offline',
      url: 'https://esa-worldcover.org/',
    },
    {
      name: 'OpenStreetMap (Nilgiris District, Rel 448985)',
      source: 'Overpass / Nominatim',
      kind: 'Actual Source Data',
      res: '298 places, 1,423 roads, 2,215 water, 305 accommodations',
      status: 'Downloaded & Cached Offline',
      url: 'https://www.openstreetmap.org/relation/448985',
    },
    {
      name: 'Open-Meteo Hourly Weather (Ooty–Coonoor)',
      source: 'Open-Meteo (ECMWF / GFS NWP)',
      kind: 'Actual NWP Data (10-min interpolated)',
      res: '~9–11 km point at 11.382°N, 76.742°E',
      status: 'Downloaded & Cached Offline',
      url: 'https://open-meteo.com/',
    },
    {
      name: 'NASA FIRMS Active Fire / Historical Archive',
      source: 'NASA EOSDIS',
      kind: firmsKeyActive ? 'Actual Source Data (MAP_KEY Active)' : 'Unavailable (MAP_KEY required)',
      res: '375 m VIIRS / 1 km MODIS',
      status: firmsKeyActive
        ? firmsCsvPresent
          ? `Downloaded & Cached (${firmsCount} hotspots)`
          : 'MAP_KEY Configured · Ready to Sync'
        : 'Offline Heuristic Active',
      url: 'https://firms.modaps.eosdis.nasa.gov/',
    },
    {
      name: 'Copernicus Data Space (Sentinel-2 NDMI)',
      source: 'ESA CDSE',
      kind: s2Present
        ? 'Actual Source Data (Sentinel-2 L2A)'
        : cdseActive
          ? 'CDSE OAuth Active'
          : 'Unavailable (OAuth required)',
      res: '10–20 m',
      status: s2Present
        ? `Cached (NDVI ${s2Status?.mean_ndvi ?? '—'}, NDMI ${s2Status?.mean_ndmi ?? '—'})`
        : cdseActive
          ? 'OAuth Configured · Ready to Sync'
          : 'VPD / RH Proxy Active',
      url: 'https://dataspace.copernicus.eu/',
    },
  ]

  return (
    <div className="space-y-4">
      <NexusPageHeader
        title="Data, Methodology & Documentation Centre"
        description="Authoritative dataset provenance, hybrid physics+AI system pipeline, hackathon operator user guide, technical glossary, and transparent limitations."
        icon={<Database className="w-4 h-4 text-agent" />}
        badges={
          <>
            <NexusBadge tone="cyan">OFFLINE CACHED</NexusBadge>
            <NexusBadge tone="blue">ZERO PAID APIS</NexusBadge>
          </>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <div className="flex items-center bg-charcoal border border-line rounded-md p-0.5 text-xs">
              {[
                { id: 'datasets' as const, label: 'Datasets & Provenance' },
                { id: 'architecture' as const, label: 'Architecture' },
                { id: 'guide' as const, label: 'User Guide' },
                { id: 'glossary' as const, label: 'Glossary & FAQ' },
              ].map((t) => (
                <button
                  key={t.id}
                  onClick={() => setDocTab(t.id)}
                  className={`px-2.5 py-1 rounded cursor-pointer transition-colors ${
                    docTab === t.id ? 'bg-electric text-white font-medium' : 'text-muted hover:text-ink'
                  }`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            <NexusButton variant="danger" onClick={onLoadHackathonDemo}>
              <Flame className="w-3.5 h-3.5" />
              Load Ooty–Coonoor Demo
            </NexusButton>
          </div>
        }
      />

      {docTab === 'datasets' && (
        <>
          <NexusCard className="p-3 overflow-x-auto">
            <div className="flex items-center justify-between gap-2 mb-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
                Authoritative Dataset Inventory
              </h3>
              <div className="flex flex-wrap items-center gap-2">
                {firmsKeyActive && (
                  <NexusButton variant="secondary" onClick={() => void handleSyncFirms()} disabled={syncingFirms}>
                    <RefreshCw className={`w-3 h-3 ${syncingFirms ? 'animate-spin' : ''}`} />
                    {syncingFirms ? 'Syncing NASA FIRMS...' : 'Sync NASA FIRMS (5d)'}
                  </NexusButton>
                )}
                {cdseActive && (
                  <NexusButton variant="secondary" onClick={() => void handleSyncSentinel2()} disabled={syncingS2}>
                    <RefreshCw className={`w-3 h-3 ${syncingS2 ? 'animate-spin' : ''}`} />
                    {syncingS2 ? 'Syncing Sentinel-2...' : 'Sync Sentinel-2 (CDSE)'}
                  </NexusButton>
                )}
              </div>
            </div>
            {s2Status?.error && (
              <div className="mb-2 px-3 py-1.5 rounded border border-fire/40 bg-fire/10 text-[11px] text-fire">
                Sentinel-2 CDSE Sync: {s2Status.error}
              </div>
            )}
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-line text-muted">
                  <th className="text-left py-2 pr-2">Dataset</th>
                  <th className="text-left py-2 px-2">Classification</th>
                  <th className="text-left py-2 px-2">Resolution &amp; Coverage</th>
                  <th className="text-left py-2 px-2">Offline Status</th>
                  <th className="text-right py-2 pl-2">Source</th>
                </tr>
              </thead>
              <tbody>
                {datasets.map((d) => (
                  <tr key={d.name} className="border-b border-line/60 last:border-0">
                    <td className="py-2 pr-2 font-medium text-ink">{d.name}</td>
                    <td className="py-2 px-2">
                      <NexusBadge tone={d.kind.startsWith('Actual') ? 'cyan' : 'amber'}>
                        {d.kind}
                      </NexusBadge>
                    </td>
                    <td className="py-2 px-2 text-muted">{d.res}</td>
                    <td className="py-2 px-2 text-muted">{d.status}</td>
                    <td className="py-2 pl-2 text-right">
                      <a
                        href={d.url}
                        target="_blank"
                        rel="noreferrer"
                        className="inline-flex items-center gap-1 text-agent hover:underline"
                      >
                        Link <ExternalLink className="w-3 h-3" />
                      </a>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </NexusCard>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
            <NexusCard className="p-3.5 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
                <ShieldAlert className="w-3.5 h-3.5 text-risk" />
                Active Dataset Provenance ({geo?.dataset_id ?? 'synthetic'})
              </h3>
              {Object.keys(prov).length > 0 ? (
                <div className="space-y-1.5 text-xs">
                  {Object.entries(prov).map(([k, v]) => (
                    <div key={k} className="bg-charcoal border border-line/80 rounded p-2">
                      <span className="text-muted uppercase text-[10px] font-semibold">{k}: </span>
                      <span className="text-ink">{String(v)}</span>
                    </div>
                  ))}
                </div>
              ) : (
                <p className="text-xs text-muted">
                  Synthetic stand-in dataset active. Switch to <strong>Nilgiris (Real)</strong> in the header for Copernicus DEM &amp; ESA WorldCover.
                </p>
              )}
            </NexusCard>

            <NexusCard className="p-3.5 space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
                <BookOpen className="w-3.5 h-3.5 text-agent" />
                4-Step Hackathon Demonstration Workflow
              </h3>
              <ol className="space-y-2 text-xs text-muted list-decimal list-inside">
                <li>
                  <strong className="text-ink">Digital Twin:</strong> Open <em>Nilgiris Twin</em> to show the real `85.5 × 58 km` terrain, OSM infrastructure, and 6.4×6.4 km area selection.
                </li>
                <li>
                  <strong className="text-ink">Fire Simulation:</strong> Advance 10-min steps in <em>Simulation Twin</em>, adjust wind/humidity sliders, and inspect individual cells.
                </li>
                <li>
                  <strong className="text-ink">Prediction &amp; Validation:</strong> Open <em>Prediction Studio</em> to inspect loaded Model 01/02 inference, Byram behaviour, and Hindcast IoU/F1 metrics.
                </li>
                <li>
                  <strong className="text-ink">Resource Optimisation &amp; Compare:</strong> Inspect MILP dispatch in <em>Resource Ops</em> and prove 69.8%–76.0% burned-area reduction in <em>Compare</em>.
                </li>
              </ol>
            </NexusCard>
          </div>
        </>
      )}

      {docTab === 'architecture' && (
        <NexusCard className="p-4 space-y-4 text-xs">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
            <Layers className="w-3.5 h-3.5 text-electric" />
            End-to-End FIRELINE AI Data Flow Architecture
          </h3>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5 text-center">
            {[
              ['1. Environmental Data', 'Copernicus DEM 30 m, ESA WorldCover 10 m, OSM, Open-Meteo'],
              ['2. Preprocessing (64×64)', 'EPSG:32643 UTM 100 m reprojection, slope, fuel load & moisture'],
              ['3. Prediction Studio', 'Model 01 Ignition ML, Model 02 Spread Forecast, Model 03 Byram, Model 04 Impact'],
              ['4. Cellular Automaton', '10-min deterministic step, wind/slope vectors, extinction @ MEXT=40%'],
              ['5. Resource Opt & Export', 'Model 05 MILP dispatch, Baseline vs Optimised Compare, CSV/JSON reports'],
            ].map(([title, sub]) => (
              <div key={title} className="bg-charcoal border border-line rounded-md p-3 space-y-1">
                <div className="font-semibold text-agent">{title}</div>
                <div className="text-[11px] text-muted">{sub}</div>
              </div>
            ))}
          </div>
          <p className="text-muted leading-relaxed">
            Predictions remain strictly isolated from active fire state computation in the Python backend. All 4,096 cells preserve coordinate traceability between `EPSG:4326` (WGS84 lat/lon) and `EPSG:32643` (UTM Zone 43N, metres).
          </p>
        </NexusCard>
      )}

      {docTab === 'guide' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <NexusCard className="p-4 space-y-2">
            <h3 className="font-semibold text-ink">Running &amp; Configuring a Wildfire Scenario</h3>
            <ul className="space-y-1.5 text-muted list-disc pl-4">
              <li>Select <strong>Nilgiris (Real)</strong> or <strong>Synthetic</strong> in the top header.</li>
              <li>In <strong>Simulation Twin</strong>, switch to <strong>Ignite</strong> mode to click new fire starts on the terrain, or choose a preset in the bottom bar.</li>
              <li>Open <strong>Overlays</strong> on the top toolbar to toggle Trees, Ignition Risk, Spread Forecast, Vulnerable Assets, and Uncertainty layers.</li>
              <li>Use the right panel tabs (<strong>Controls</strong>, <strong>Inspector</strong>, <strong>Fleet</strong>) to mutate weather live or track firefighting vehicles in 3D.</li>
            </ul>
          </NexusCard>
          <NexusCard className="p-4 space-y-2">
            <h3 className="font-semibold text-ink">Reading Forecasts, Uncertainty &amp; Exports</h3>
            <ul className="space-y-1.5 text-muted list-disc pl-4">
              <li>Use <strong>Prediction Studio</strong> (`Ctrl+K` → Prediction Studio) to inspect loaded Model 01 drivers, Model 02 multi-horizon perimeter forecasts, and Model 03 Byram intensity.</li>
              <li>Open <strong>Compare</strong> to run paired identical-seed benchmarks comparing Baseline vs Optimised containment.</li>
              <li>Open <strong>Analytics</strong> to download CSV timestep history or full JSON scenario reports.</li>
            </ul>
          </NexusCard>
        </div>
      )}

      {docTab === 'glossary' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <NexusCard className="p-4 space-y-2">
            <h3 className="font-semibold text-ink flex items-center gap-1.5">
              <HelpCircle className="w-3.5 h-3.5 text-agent" /> Technical Glossary
            </h3>
            <dl className="space-y-2 text-[11px]">
              <div><dt className="font-semibold text-ink">Byram Fireline Intensity (kW/m)</dt><dd className="text-muted">Rate of heat energy released per unit length of fire front (`I = H · w · R`).</dd></div>
              <div><dt className="font-semibold text-ink">IoU / Critical Success Index</dt><dd className="text-muted">Overlap between predicted and observed fire cells (`TP / (TP + FP + FN)`).</dd></div>
              <div><dt className="font-semibold text-ink">Spatial-Block CV (`GroupKFold`)</dt><dd className="text-muted">Cross-validation across disjoint `16×16` geographic blocks to prevent spatial leakage.</dd></div>
              <div><dt className="font-semibold text-ink">MEXT (40% Moisture of Extinction)</dt><dd className="text-muted">Dead-fuel moisture threshold above which simulated cellular combustion ceases.</dd></div>
            </dl>
          </NexusCard>
          <NexusCard className="p-4 space-y-2">
            <h3 className="font-semibold text-ink">Frequently Asked Questions</h3>
            <div className="space-y-2 text-[11px]">
              <div>
                <p className="font-semibold text-agent">Are Predictions treated as confirmed wildfires?</p>
                <p className="text-muted">No. All AI forecasts and demo incidents carry explicit `is_prediction` / `DEMO / SIMULATION` flags.</p>
              </div>
              <div>
                <p className="font-semibold text-agent">Does the simulation run offline?</p>
                <p className="text-muted">Yes. Cached DEM, WorldCover, OSM, weather, ML `.joblib` artefacts, and Plotly/Three.js assets run 100% locally with zero paid APIs.</p>
              </div>
            </div>
          </NexusCard>
        </div>
      )}
    </div>
  )
}
