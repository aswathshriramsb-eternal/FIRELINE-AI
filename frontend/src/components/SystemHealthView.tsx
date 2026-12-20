import { useEffect, useState } from 'react'
import { Activity, AlertTriangle, CheckCircle2, Cpu, Database, Play, Server, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

interface ModelStatusEntry {
  num: string
  name: string
  category: string
  endpoint: string
  implementation_status: string
  training_status: string
  artefact_status: string
  inference_status: string
  validation_status: string
  technical_ready: boolean
  real_world_validated: boolean
  model_version: string
  inputs: string
  known_limitations: string[]
  last_successful_test: string | null
}

export function SystemHealthView() {
  const [health, setHealth] = useState<Record<string, unknown> | null>(null)
  const [registry, setRegistry] = useState<{
    total_models: number
    technically_ready_count: number
    real_world_validated_count: number
    models: ModelStatusEntry[]
  } | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [probeState, setProbeState] = useState<Record<string, string>>({})

  useEffect(() => {
    let active = true
    Promise.all([
      api.getHealth().catch(() => null),
      api.getModelsStatus(),
    ])
      .then(([h, reg]) => {
        if (!active) return
        setHealth(h as Record<string, unknown> | null)
        setRegistry(reg)
      })
      .catch((e) => {
        if (!active) return
        setError(String(e))
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const probeModel = async (m: ModelStatusEntry) => {
    if (m.num === '10') {
      setProbeState((p) => ({ ...p, [m.num]: 'Standalone service (port 8010); tested via Alert backend.' }))
      return
    }
    setProbeState((p) => ({ ...p, [m.num]: 'Testing...' }))
    const t0 = performance.now()
    try {
      const res = await fetch(m.endpoint)
      const ms = Math.round(performance.now() - t0)
      if (!res.ok) {
        const txt = await res.text()
        setProbeState((p) => ({ ...p, [m.num]: `ERROR HTTP ${res.status}: ${txt.slice(0, 80)}` }))
      } else {
        setProbeState((p) => ({ ...p, [m.num]: `HTTP 200 verified (${ms} ms)` }))
      }
    } catch (e) {
      setProbeState((p) => ({ ...p, [m.num]: `ERROR: ${String(e)}` }))
    }
  }

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-5">
      <NexusPageHeader
        title="System Health & Truthful Model Status Registry (Models 01–12)"
        description="Strictly separates technical inference readiness from real-world scientific validation. Synthetic demo trainings and heuristic fallbacks are explicitly labelled."
        icon={<Server className="w-4 h-4 text-agent" />}
        badges={
          <>
            <NexusBadge tone={health ? 'cyan' : 'orange'}>
              {loading ? 'CHECKING' : health ? 'BACKEND CONNECTED' : 'DISCONNECTED'}
            </NexusBadge>
            <NexusBadge tone="blue">
              {registry ? `${registry.technically_ready_count}/${registry.total_models} INFERENCE READY` : 'LOADING'}
            </NexusBadge>
            <NexusBadge tone="amber">
              {registry ? `${registry.real_world_validated_count}/${registry.total_models} REAL-WORLD VALIDATED` : 'CHECKING'}
            </NexusBadge>
          </>
        }
      />

      {error && (
        <div className="p-3 rounded-lg bg-critical/15 border border-critical/45 text-xs text-critical">
          Failed to load model status registry: {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <NexusCard className="p-3.5">
          <div className="text-[11px] text-muted flex items-center gap-1.5"><Activity className="w-3.5 h-3.5 text-agent" /> Frontend Runtime</div>
          <div className="text-sm font-semibold text-agent mt-1">ONLINE (React 19 + WebGL)</div>
        </NexusCard>
        <NexusCard className="p-3.5">
          <div className="text-[11px] text-muted flex items-center gap-1.5"><Server className="w-3.5 h-3.5 text-agent" /> Backend FastAPI</div>
          <div className={`text-sm font-semibold mt-1 ${health ? 'text-agent' : 'text-fire'}`}>
            {loading ? 'Checking...' : health ? `CONNECTED (${String(health.active_dataset ?? health.dataset_id ?? 'nilgiris')})` : 'DISCONNECTED'}
          </div>
        </NexusCard>
        <NexusCard className="p-3.5">
          <div className="text-[11px] text-muted flex items-center gap-1.5"><Database className="w-3.5 h-3.5 text-electric" /> Offline Datasets</div>
          <div className="text-sm font-semibold text-ink mt-1">Copernicus DEM + ESA WorldCover + OSM</div>
        </NexusCard>
        <NexusCard className="p-3.5">
          <div className="text-[11px] text-muted flex items-center gap-1.5"><Cpu className="w-3.5 h-3.5 text-risk" /> Technical vs Scientific Gate</div>
          <div className="text-sm font-semibold text-ink mt-1 tabular-nums">
            {registry ? `${registry.technically_ready_count} Tech Ready · ${registry.real_world_validated_count} Field Validated` : '—'}
          </div>
        </NexusCard>
      </div>

      <NexusCard className="overflow-hidden">
        <div className="px-4 py-2.5 border-b border-line flex items-center justify-between text-xs font-semibold text-ink bg-charcoal/60">
          <span>Model 01–12 Truthful Status Matrix</span>
          <span className="text-[11px] font-normal text-muted">
            Inference readiness ≠ Real-world predictive validation
          </span>
        </div>
        <div className="divide-y divide-line">
          {(registry?.models ?? []).map((m) => (
            <div key={m.num} className="px-4 py-3.5 space-y-2 text-xs">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-semibold text-ink flex items-center gap-2">
                    <span>{m.name}</span>
                    <span className="text-[10px] font-mono text-muted">v{m.model_version}</span>
                  </div>
                  <div className="text-[11px] text-muted">{m.category}</div>
                </div>
                <div className="flex flex-wrap items-center gap-1.5">
                  <NexusBadge tone={m.inference_status === 'INFERENCE VERIFIED' ? 'cyan' : 'orange'}>
                    <CheckCircle2 className="w-3 h-3" />
                    {m.inference_status}
                  </NexusBadge>
                  <NexusBadge tone={m.real_world_validated ? 'blue' : 'amber'}>
                    <ShieldAlert className="w-3 h-3" />
                    {m.validation_status}
                  </NexusBadge>
                  <NexusButton variant="secondary" onClick={() => void probeModel(m)}>
                    <Play className="w-3 h-3 text-agent" />
                    Test Inference
                  </NexusButton>
                </div>
              </div>

              {probeState[m.num] && (
                <div className="text-[11px] font-mono px-2.5 py-1 rounded bg-obsidian border border-line text-agent">
                  Live probe ({m.endpoint}): {probeState[m.num]}
                </div>
              )}

              <div className="grid grid-cols-1 md:grid-cols-3 gap-2 text-[11px]">
                <div className="bg-charcoal/70 border border-line/70 rounded px-2.5 py-1.5 space-y-0.5">
                  <div><span className="text-muted">Implementation:</span> <span className="text-ink font-medium">{m.implementation_status}</span></div>
                  <div><span className="text-muted">Training:</span> <span className="text-ink">{m.training_status}</span></div>
                  <div><span className="text-muted">Artefact:</span> <span className="text-agent">{m.artefact_status}</span></div>
                </div>
                <div className="bg-charcoal/70 border border-line/70 rounded px-2.5 py-1.5 space-y-0.5">
                  <div><span className="text-muted">Inputs:</span> <span className="text-ink">{m.inputs}</span></div>
                  {m.last_successful_test && (
                    <div className="text-[10px] text-muted tabular-nums">
                      Last verified: {m.last_successful_test}
                    </div>
                  )}
                </div>
                <div className="bg-charcoal/70 border border-line/70 rounded px-2.5 py-1.5 flex items-start gap-1.5">
                  <AlertTriangle className="w-3.5 h-3.5 text-depot shrink-0 mt-0.5" />
                  <div className="space-y-0.5">
                    {m.known_limitations.map((lim, i) => (
                      <div key={i} className="text-muted leading-snug">{lim}</div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </NexusCard>
    </div>
  )
}
