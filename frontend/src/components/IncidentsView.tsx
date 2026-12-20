import { useCallback, useEffect, useMemo, useState } from 'react'
import { AlertTriangle, ArrowUpDown, CheckCircle2, RefreshCw, Search, ShieldAlert } from 'lucide-react'
import { api } from '../api'
import { DualNotificationConsole, type DualTab } from './DualNotificationConsole'
import { NexusBadge, NexusButton, NexusCard, NexusPageHeader } from './ui/NexusUI'

interface IncidentItem {
  incident_id: string
  latitude: number
  longitude: number
  first_observed_at: string
  last_observed_at: string
  sources: string[]
  detection_count: number
  max_confidence: number
  freshness_hours: number
  is_stale: boolean
  is_simulation: boolean
  verification_status: string
}

type SortKey = 'id' | 'confidence' | 'observed' | 'status'

export function IncidentsView() {
  const [incidents, setIncidents] = useState<IncidentItem[]>([])
  const [rawCount, setRawCount] = useState(0)
  const [firmsPresent, setFirmsPresent] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [query, setQuery] = useState('')
  const [statusFilter, setStatusFilter] = useState('ALL')
  const [sortBy, setSortBy] = useState<SortKey>('observed')
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc')
  const [selected, setSelected] = useState<IncidentItem | null>(null)
  const [toast, setToast] = useState<string | null>(null)
  const [workspaceTab, setWorkspaceTab] = useState<'verification' | DualTab>('verification')

  const refresh = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const res = await api.getModel08Incidents()
      const list = (res.incidents || []) as unknown as IncidentItem[]
      setIncidents(list)
      setRawCount(res.raw_detection_count || 0)
      setFirmsPresent(Boolean(res.local_firms_csv_present))
      if (list.length > 0) {
        setSelected((prev) => (prev ? list.find((item) => item.incident_id === prev.incident_id) ?? list[0] : list[0]))
      }
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const toggleSort = (key: SortKey) => {
    if (sortBy === key) setSortDir((d) => (d === 'asc' ? 'desc' : 'asc'))
    else {
      setSortBy(key)
      setSortDir('desc')
    }
  }

  const filteredAndSorted = useMemo(() => {
    const q = query.trim().toLowerCase()
    const list = incidents.filter((inc) => {
      const okStatus = statusFilter === 'ALL' || inc.verification_status === statusFilter
      const okQuery =
        !q ||
        inc.incident_id.toLowerCase().includes(q) ||
        inc.sources.join(' ').toLowerCase().includes(q)
      return okStatus && okQuery
    })
    return [...list].sort((a, b) => {
      let cmp = 0
      if (sortBy === 'id') cmp = a.incident_id.localeCompare(b.incident_id)
      else if (sortBy === 'confidence') cmp = a.max_confidence - b.max_confidence
      else if (sortBy === 'status') cmp = a.verification_status.localeCompare(b.verification_status)
      else cmp = a.last_observed_at.localeCompare(b.last_observed_at)
      return sortDir === 'asc' ? cmp : -cmp
    })
  }, [incidents, query, statusFilter, sortBy, sortDir])

  const handleSubmitDemo = async () => {
    try {
      await api.ingestModel08Hotspot({
        detection_id: `DEMO-${Date.now()}`,
        source: 'DEMO_SIMULATION',
        latitude: 11.382,
        longitude: 76.742,
        observed_at: new Date().toISOString(),
        confidence: 0.86,
        is_simulation: true,
        note: '[DEMO / SIMULATION] Manual command-centre incident submission',
      })
      setToast('Submitted [DEMO / SIMULATION] incident to Model 08 verifier.')
      await refresh()
    } catch (e) {
      setError(String(e))
    }
  }

  const handleVerify = async (incidentId: string, nextStatus: string) => {
    try {
      await api.verifyModel08Incident(incidentId, nextStatus)
      setToast(`Updated ${incidentId} → ${nextStatus}`)
      await refresh()
    } catch (e) {
      setError(String(e))
    }
  }

  const confirmedCount = incidents.filter((i) => i.verification_status === 'CONFIRMED_BY_AUTHORISED_SOURCE').length
  const simCount = incidents.filter((i) => i.is_simulation).length

  return (
    <div className="flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-4">
      <NexusPageHeader
        title="Incident Management & Verification"
        description="Model 08 clustered hotspot detection and manual incident intake. Simulated entries are explicitly tagged and never conflated with confirmed satellite observations."
        icon={<ShieldAlert className="w-4 h-4 text-fire" />}
        badges={
          <>
            <NexusBadge tone="orange">MODEL 08</NexusBadge>
            <NexusBadge tone={firmsPresent ? 'cyan' : 'amber'}>
              {firmsPresent ? 'FIRMS CSV Loaded' : 'Offline Fallback'}
            </NexusBadge>
          </>
        }
        actions={
          <>
            <NexusButton
              variant="secondary"
              onClick={async () => {
                const res = await api.syncModel08Firms(5)
                setToast(`NASA FIRMS sync: ${Number(res.count ?? 0)} Nilgiris hotspot(s) in last 5 days.`)
                await refresh()
              }}
            >
              Sync NASA FIRMS
            </NexusButton>
            <NexusButton variant="danger" onClick={() => void handleSubmitDemo()}>
              + Submit [DEMO / SIMULATION]
            </NexusButton>
            <NexusButton variant="secondary" onClick={() => void refresh()} aria-label="Refresh incidents">
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </NexusButton>
          </>
        }
      />

      {/* Compact Metric Strip */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 tabular-nums">
        <NexusCard className="px-3.5 py-2.5">
          <div className="text-[11px] text-muted">Active Incidents</div>
          <div className="text-lg font-semibold text-ink">{incidents.length}</div>
        </NexusCard>
        <NexusCard className="px-3.5 py-2.5">
          <div className="text-[11px] text-muted">Raw Detections</div>
          <div className="text-lg font-semibold text-agent">{rawCount}</div>
        </NexusCard>
        <NexusCard className="px-3.5 py-2.5">
          <div className="text-[11px] text-muted">Simulation / Demo</div>
          <div className="text-lg font-semibold text-depot">{simCount}</div>
        </NexusCard>
        <NexusCard className="px-3.5 py-2.5">
          <div className="text-[11px] text-muted">Authorised Confirmed</div>
          <div className="text-lg font-semibold text-electric">{confirmedCount}</div>
        </NexusCard>
      </div>

      {toast && (
        <div className="px-3.5 py-2 rounded-md bg-agent/10 border border-agent/40 text-xs text-agent flex justify-between items-center">
          <span>{toast}</span>
          <button onClick={() => setToast(null)} className="underline cursor-pointer">Dismiss</button>
        </div>
      )}
      {error && (
        <div className="px-3.5 py-2 rounded-md bg-critical/15 border border-critical/45 text-xs text-critical">{error}</div>
      )}

      {/* Workspace Switcher: Model 08 + System A Ops + System B Community + Audit */}
      <div className="flex flex-wrap gap-2 border-b border-line pb-2">
        {(
          [
            ['verification', 'Incident Verification (Model 08)'],
            ['operations', 'System A · Operations Alerts'],
            ['community', 'System B · Community Geo-Alerts & Approval'],
            ['audit', 'Delivery Tracking & Audit Log'],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            onClick={() => setWorkspaceTab(id)}
            className={`px-3 py-1.5 rounded-md text-xs font-medium cursor-pointer transition-colors ${
              workspaceTab === id
                ? 'bg-electric text-white'
                : 'bg-charcoal text-muted hover:text-ink border border-line'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {workspaceTab !== 'verification' ? (
        <DualNotificationConsole activeSubTab={workspaceTab} />
      ) : (
        <>
      {/* Search & Status Filters */}
      <div className="flex flex-wrap items-center gap-2">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="w-3.5 h-3.5 text-muted absolute left-2.5 top-2.5" />
          <input
            aria-label="Search incidents"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search incident ID or source..."
            className="w-full pl-8 pr-3 py-1.5 rounded-md bg-charcoal border border-line text-xs text-ink"
          />
        </div>
        <select
          aria-label="Filter incident verification status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-2.5 py-1.5 rounded-md bg-charcoal border border-line text-xs text-ink"
        >
          <option value="ALL">All Statuses</option>
          <option value="UNVERIFIED">UNVERIFIED</option>
          <option value="POTENTIAL_DETECTION">POTENTIAL_DETECTION</option>
          <option value="CORROBORATED_DETECTION">CORROBORATED_DETECTION</option>
          <option value="CONFIRMED_BY_AUTHORISED_SOURCE">CONFIRMED_BY_AUTHORISED_SOURCE</option>
          <option value="RESOLVED">RESOLVED</option>
        </select>
      </div>

      {/* Structured Sortable Incident Table + Contextual Inspector */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
        <NexusCard className="lg:col-span-2 overflow-hidden">
          {loading ? (
            <div className="p-6 text-xs text-muted">Loading Model 08 incident feed...</div>
          ) : filteredAndSorted.length === 0 ? (
            <div className="p-6 text-xs text-muted">
              No matching incidents found. Submit a clearly labelled [DEMO / SIMULATION] incident above or import a local NASA FIRMS CSV.
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-xs tabular-nums">
                <thead className="bg-charcoal/80 border-b border-line text-muted">
                  <tr>
                    <th className="text-left py-2.5 px-3 font-medium">
                      <button onClick={() => toggleSort('id')} className="inline-flex items-center gap-1 hover:text-ink cursor-pointer">
                        Incident ID <ArrowUpDown className="w-3 h-3" />
                      </button>
                    </th>
                    <th className="text-left py-2.5 px-2 font-medium">Origin</th>
                    <th className="text-left py-2.5 px-2 font-medium">Coordinates</th>
                    <th className="text-right py-2.5 px-2 font-medium">
                      <button onClick={() => toggleSort('confidence')} className="inline-flex items-center gap-1 hover:text-ink cursor-pointer">
                        Conf. <ArrowUpDown className="w-3 h-3" />
                      </button>
                    </th>
                    <th className="text-left py-2.5 px-2 font-medium">
                      <button onClick={() => toggleSort('observed')} className="inline-flex items-center gap-1 hover:text-ink cursor-pointer">
                        Last Observed <ArrowUpDown className="w-3 h-3" />
                      </button>
                    </th>
                    <th className="text-left py-2.5 px-3 font-medium">
                      <button onClick={() => toggleSort('status')} className="inline-flex items-center gap-1 hover:text-ink cursor-pointer">
                        Verification <ArrowUpDown className="w-3 h-3" />
                      </button>
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-line/60">
                  {filteredAndSorted.map((inc) => {
                    const isSel = selected?.incident_id === inc.incident_id
                    return (
                      <tr
                        key={inc.incident_id}
                        onClick={() => setSelected(inc)}
                        className={`cursor-pointer transition-colors ${
                          isSel ? 'bg-elevated' : 'hover:bg-charcoal/60'
                        }`}
                      >
                        <td className="py-2.5 px-3 font-medium text-ink">
                          <div className="flex items-center gap-1.5">
                            <AlertTriangle className="w-3.5 h-3.5 text-fire shrink-0" />
                            <span className="font-mono">{inc.incident_id}</span>
                          </div>
                        </td>
                        <td className="py-2.5 px-2">
                          <NexusBadge tone={inc.is_simulation ? 'amber' : 'cyan'}>
                            {inc.is_simulation ? 'SIMULATION' : 'OBSERVED'}
                          </NexusBadge>
                        </td>
                        <td className="py-2.5 px-2 text-muted">
                          {inc.latitude.toFixed(3)}°N, {inc.longitude.toFixed(3)}°E
                        </td>
                        <td className="py-2.5 px-2 text-right font-medium text-ink">
                          {Math.round(inc.max_confidence * 100)}%
                        </td>
                        <td className="py-2.5 px-2 text-muted text-[11px]">
                          {inc.last_observed_at.slice(0, 19).replace('T', ' ')}
                        </td>
                        <td className="py-2.5 px-3">
                          <span className="px-1.5 py-0.5 rounded bg-obsidian border border-line text-[10px] text-ink">
                            {inc.verification_status}
                          </span>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </NexusCard>

        <NexusCard className="p-4 space-y-3">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
            Incident Detail & Verification
          </h3>
          {!selected ? (
            <p className="text-xs text-muted">Select an incident row to inspect provenance, timeline, and verification actions.</p>
          ) : (
            <div className="space-y-2.5 text-xs">
              <div className="p-2.5 rounded bg-charcoal border border-line space-y-1">
                <div className="flex items-center justify-between">
                  <span className="font-mono font-semibold text-ink">{selected.incident_id}</span>
                  <NexusBadge tone={selected.is_simulation ? 'amber' : 'cyan'}>
                    {selected.is_simulation ? 'DEMO / SIMULATION' : 'Observed'}
                  </NexusBadge>
                </div>
                <div className="text-[11px] text-muted">
                  Sources: {selected.sources.join(', ')}
                </div>
              </div>

              <div className="space-y-1.5 tabular-nums">
                <div className="flex justify-between"><span className="text-muted">Status</span><span className="font-semibold text-fire">{selected.verification_status}</span></div>
                <div className="flex justify-between"><span className="text-muted">Coordinates</span><span>{selected.latitude.toFixed(5)}°N, {selected.longitude.toFixed(5)}°E</span></div>
                <div className="flex justify-between"><span className="text-muted">Max Confidence</span><span>{Math.round(selected.max_confidence * 100)}%</span></div>
                <div className="flex justify-between"><span className="text-muted">Clustered Detections</span><span>{selected.detection_count}</span></div>
                <div className="flex justify-between"><span className="text-muted">First Observed</span><span className="text-[11px]">{selected.first_observed_at.slice(0, 19).replace('T', ' ')}</span></div>
                <div className="flex justify-between"><span className="text-muted">Freshness</span><span>{selected.freshness_hours.toFixed(1)} hrs</span></div>
              </div>

              <div className="pt-2 border-t border-line flex flex-wrap gap-2">
                <NexusButton
                  variant="primary"
                  className="flex-1"
                  onClick={() => void handleVerify(selected.incident_id, 'CONFIRMED_BY_AUTHORISED_SOURCE')}
                >
                  <CheckCircle2 className="w-3.5 h-3.5" /> Confirm
                </NexusButton>
                <NexusButton
                  variant="secondary"
                  className="flex-1"
                  onClick={() => void handleVerify(selected.incident_id, 'RESOLVED')}
                >
                  Resolve
                </NexusButton>
              </div>
            </div>
          )}
        </NexusCard>
      </div>
        </>
      )}
    </div>
  )
}
