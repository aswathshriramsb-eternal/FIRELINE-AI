import { useCallback, useEffect, useRef, useState } from 'react'
import { Bell, CheckCircle2, Globe2, MapPin, Radio, RefreshCw, Send, ShieldCheck, Smartphone, Users, XCircle } from 'lucide-react'
import { api } from '../api'
import { NexusBadge, NexusButton, NexusCard } from './ui/NexusUI'

interface LocalityOption {
  name: string
  kind: string
  lat: number
  lon: number
}

interface MatchedSub {
  subscription_id: string
  subscriber_label: string
  locality_name: string
  distance_km: number
  incident_radius_km: number
  subscription_radius_km: number
  reason: string
  delivery_channel: string
}

interface OpsAlertItem {
  alert_id: string
  incident_id: string
  event_type: string
  severity: string
  timestamp: string
  location_name: string
  latitude: number
  longitude: number
  source: string
  simulation_mode: boolean
  title_en: string
  title_ta: string
  message_en: string
  message_ta: string
  status: string
  delivery_status: string
  delivery_attempts: number
  ws_delivered_count: number
  fcm_sent_count: number
  acknowledged_by: string | null
}

interface CommunityAlertItem {
  alert_id: string
  incident_id: string
  state: 'PROPOSED' | 'APPROVED' | 'REJECTED' | 'DISPATCHED'
  severity: string
  location_name: string
  latitude: number
  longitude: number
  impact_radius_km: number
  simulation_mode: boolean
  is_ml_prediction_only: boolean
  public_broadcast_enabled: boolean
  title_en: string
  title_ta: string
  message_en: string
  message_ta: string
  affected_settlements: string[]
  matched_subscriptions: MatchedSub[]
  matched_count: number
  proposed_by: string
  proposed_at: string
  approved_by: string | null
  approved_role: string | null
  delivery_status: string
  ws_delivered_count: number
  fcm_sent_count: number
}

interface SubscriptionItem {
  subscription_id: string
  subscriber_label: string
  locality_name: string
  latitude: number
  longitude: number
  radius_km: number
  language_pref: string
  delivery_channel: string
  location_consent_granted: boolean
}

export type DualTab = 'operations' | 'community' | 'audit'

export function DualNotificationConsole({ activeSubTab }: { activeSubTab: DualTab }) {
  const [hubStatus, setHubStatus] = useState<Record<string, unknown> | null>(null)
  const [opsAlerts, setOpsAlerts] = useState<OpsAlertItem[]>([])
  const [commAlerts, setCommAlerts] = useState<CommunityAlertItem[]>([])
  const [subs, setSubs] = useState<SubscriptionItem[]>([])
  const [localities, setLocalities] = useState<LocalityOption[]>([])
  const [deliveries, setDeliveries] = useState<Array<Record<string, unknown>>>([])
  const [audits, setAudits] = useState<Array<Record<string, unknown>>>([])
  const [loading, setLoading] = useState(true)
  const [refreshing, setRefreshing] = useState(false)
  const [banner, setBanner] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  // Community voluntary subscription form
  const [subLabel, setSubLabel] = useState('Ooty Demo Resident')
  const [selectedLocality, setSelectedLocality] = useState('Udhagamandalam')
  const [subRadius, setSubRadius] = useState(2.5)
  const [subLang, setSubLang] = useState<'en' | 'ta' | 'both'>('both')
  const [subChannel, setSubChannel] = useState<'FCM' | 'WEBSOCKET' | 'BROWSER'>('BROWSER')
  const [subConsent, setSubConsent] = useState(true)

  // Approver identity
  const [approverId, setApproverId] = useState('duty-officer-nilgiris')
  const [approverRole, setApproverRole] = useState<'INCIDENT_MANAGER' | 'AUTHORISED_DUTY_OFFICER'>('AUTHORISED_DUTY_OFFICER')

  // Browser Web Notification support (System B)
  const [browserPerm, setBrowserPerm] = useState<string>(
    typeof window !== 'undefined' && 'Notification' in window ? window.Notification.permission : 'unsupported',
  )
  const [wsCommConnected, setWsCommConnected] = useState(false)
  const wsRef = useRef<WebSocket | null>(null)

  const refreshAll = useCallback(async (isInitial = false) => {
    if (isInitial) setLoading(true)
    else setRefreshing(true)
    setError(null)
    try {
      const [statusRes, opsRes, commRes, subsRes, locRes, dlvRes, audRes] = await Promise.all([
        api.getNotificationsStatus(),
        api.getOperationsAlerts(),
        api.getCommunityAlerts(),
        api.getCommunitySubscriptions(),
        api.getCommunityLocalities(),
        api.getDeliveryRecords(),
        api.getAuditLogs(),
      ])
      setHubStatus(statusRes)
      setOpsAlerts(opsRes as unknown as OpsAlertItem[])
      setCommAlerts(commRes as unknown as CommunityAlertItem[])
      setSubs(subsRes as unknown as SubscriptionItem[])
      setLocalities(locRes.localities || [])
      if (locRes.localities?.length && !locRes.localities.some((l) => l.name === selectedLocality)) {
        setSelectedLocality(locRes.localities[0].name)
      }
      setDeliveries(dlvRes)
      setAudits(audRes)
    } catch (e) {
      setError(String(e))
    } finally {
      setLoading(false)
      setRefreshing(false)
    }
  }, [selectedLocality])

  useEffect(() => {
    void refreshAll(true)
  }, [refreshAll])

  // Optional live browser notification listener on WS /ws/community (approved warnings only)
  useEffect(() => {
    const hubUrl = String(hubStatus?.hub_url || 'http://127.0.0.1:8010')
    if (!hubStatus?.hub_reachable) return
    const wsUrl = `${hubUrl.replace(/^http/, 'ws')}/ws/community`
    let closed = false
    try {
      const ws = new WebSocket(wsUrl)
      wsRef.current = ws
      ws.onopen = () => {
        if (!closed) setWsCommConnected(true)
      }
      ws.onclose = () => {
        if (!closed) setWsCommConnected(false)
      }
      ws.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data)
          const alert = parsed?.alert as CommunityAlertItem | undefined
          if (alert && typeof window !== 'undefined' && 'Notification' in window && window.Notification.permission === 'granted') {
            new window.Notification(alert.title_en, {
              body: `${alert.message_en}\n${alert.message_ta}`,
              tag: alert.alert_id,
            })
          }
          void refreshAll()
        } catch {
          // ignore malformed WS frames
        }
      }
      return () => {
        closed = true
        ws.close()
      }
    } catch {
      return undefined
    }
  }, [hubStatus?.hub_reachable, hubStatus?.hub_url, refreshAll])

  const requestBrowserNotifications = async () => {
    if (typeof window === 'undefined' || !('Notification' in window)) {
      setBanner('Browser Notification API unavailable in this environment.')
      return
    }
    const res = await window.Notification.requestPermission()
    setBrowserPerm(res)
    setBanner(`Browser notifications permission: ${res}`)
  }

  const handleDispatchFromSim = async (includeProposal: boolean) => {
    setError(null)
    try {
      const res = await api.dispatchSimulationIncident({
        event_type: 'FIRE_IGNITION',
        dispatch_operations: true,
        create_community_proposal: includeProposal,
      })
      const errs = (res.errors as string[] | undefined) || []
      if (errs.length > 0) {
        setError(errs.join(' | '))
      } else {
        setBanner(
          includeProposal
            ? `Shared Incident ${String(res.incident_id)} sent to System A Operations + System B Proposal (awaiting approval).`
            : `Shared Incident ${String(res.incident_id)} dispatched to System A Operations.`,
        )
      }
      await refreshAll()
    } catch (e) {
      setError(String(e))
    }
  }

  const handleCreateSubscription = async () => {
    const loc = localities.find((l) => l.name === selectedLocality) ?? localities[0]
    if (!loc) return
    setError(null)
    try {
      await api.createCommunitySubscription({
        subscriber_label: subLabel.trim() || 'Community Subscriber',
        locality_name: loc.name,
        latitude: loc.lat,
        longitude: loc.lon,
        radius_km: subRadius,
        language_pref: subLang,
        location_consent_granted: subConsent,
        delivery_channel: subChannel,
      })
      setBanner(`Registered voluntary geo-subscription for ${loc.name} (${subRadius} km).`)
      await refreshAll()
    } catch (e) {
      setError(String(e))
    }
  }

  const handleApprove = async (alertId: string) => {
    setError(null)
    try {
      await api.approveCommunityAlert(alertId, {
        approver_id: approverId,
        approver_role: approverRole,
        approval_note: 'Approved via FIRELINE Command Console (DEMO / SIMULATION).',
      })
      setBanner(`Authorised & dispatched community alert ${alertId}.`)
      await refreshAll()
    } catch (e) {
      setError(String(e))
    }
  }

  const handleReject = async (alertId: string) => {
    setError(null)
    try {
      await api.rejectCommunityAlert(alertId, {
        approver_id: approverId,
        approver_role: approverRole,
        approval_note: 'Rejected by duty officer.',
      })
      setBanner(`Rejected community proposal ${alertId}.`)
      await refreshAll()
    } catch (e) {
      setError(String(e))
    }
  }

  const hubHealth = (hubStatus?.hub_health as Record<string, unknown> | undefined) || {}
  const simSum = (hubStatus?.simulation_summary as Record<string, unknown> | undefined) || {}

  return (
    <div className="space-y-4">
      {/* Shared Status & Simulation Bridge Bar */}
      <NexusCard className="p-3.5 flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-xs font-semibold text-ink">
            <Radio className="w-3.5 h-3.5 text-agent" />
            <span>Dual Notification Hub</span>
            <NexusBadge tone={hubStatus?.hub_reachable ? 'cyan' : 'amber'}>
              {hubStatus?.hub_reachable ? '8010 Connected' : '8010 Offline'}
            </NexusBadge>
            <NexusBadge tone={hubHealth.fcm_configured ? 'blue' : 'amber'}>
              {hubHealth.fcm_configured ? 'FCM Configured' : 'FCM Env Pending · WS Active'}
            </NexusBadge>
            <NexusBadge tone="orange">
              {hubHealth.public_warning_broadcast_enabled ? 'Official Public Broadcast ON' : 'Public Broadcast Disabled (Demo Only)'}
            </NexusBadge>
          </div>
          <p className="text-[11px] text-muted tabular-nums">
            Live Twin State: Step {String(simSum.step ?? 0)} · {String(simSum.burning_cells ?? 0)} burning cells ·{' '}
            {Number(simSum.latitude ?? 11.382).toFixed(4)}°N, {Number(simSum.longitude ?? 76.742).toFixed(4)}°E · Impact R={String(simSum.impact_radius_km ?? 2)} km
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <NexusButton variant="primary" onClick={() => void handleDispatchFromSim(true)}>
            <Send className="w-3.5 h-3.5" /> Emit Sim Incident (Ops + Proposed Community)
          </NexusButton>
          <NexusButton
            variant="secondary"
            onClick={async () => {
              const r = await api.processDualRetryQueue()
              setBanner(`Retry processed: Ops ${r.operations_delivered}/${r.operations_checked}, Community ${r.community_delivered}/${r.community_checked}`)
              await refreshAll()
            }}
          >
            Process Retry Queue
          </NexusButton>
          <NexusButton variant="secondary" onClick={() => void refreshAll()}>
            <RefreshCw className={`w-3.5 h-3.5 ${refreshing ? 'animate-spin' : ''}`} /> Refresh
          </NexusButton>
        </div>
      </NexusCard>

      {banner && (
        <div className="px-3.5 py-2 rounded-md bg-agent/10 border border-agent/40 text-xs text-agent flex justify-between items-center">
          <span>{banner}</span>
          <button onClick={() => setBanner(null)} className="underline cursor-pointer">Dismiss</button>
        </div>
      )}
      {error && (
        <div className="px-3.5 py-2 rounded-md bg-critical/15 border border-critical/45 text-xs text-critical">{error}</div>
      )}

      {/* SYSTEM A: INTERNAL OPERATIONS + FIRELINE ALERT SMARTPHONE PREVIEW */}
      {activeSubTab === 'operations' && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-electric" />
              System A — Internal Operations Alerts ({opsAlerts.length})
            </h3>
            <span className="text-[11px] text-muted">Recipients: Control Room, Incident Managers, Response Teams, Demo Fire Units</span>
          </div>
          {loading ? (
            <div className="p-4 rounded-lg bg-charcoal border border-line text-xs text-muted">Loading operations alert queue...</div>
          ) : (
            <div className="grid grid-cols-1 xl:grid-cols-3 gap-4 items-start">
              <div className="xl:col-span-2">
                {opsAlerts.length === 0 ? (
                  <NexusCard className="p-5 text-xs text-muted">
                    No internal operations alerts yet. Advance the simulation and click "Emit Sim Incident" above.
                  </NexusCard>
                ) : (
                  <div className="grid grid-cols-1 lg:grid-cols-2 gap-3">
                    {opsAlerts.map((a) => (
                      <NexusCard key={a.alert_id} className="p-4 space-y-2 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono font-semibold text-ink">{a.alert_id}</span>
                          <div className="flex items-center gap-1.5">
                            <NexusBadge tone={a.severity === 'CRITICAL' ? 'red' : 'amber'}>{a.severity}</NexusBadge>
                            <NexusBadge tone={a.status === 'ACKNOWLEDGED' ? 'cyan' : 'blue'}>{a.status}</NexusBadge>
                          </div>
                        </div>
                        <div className="font-medium text-ink">{a.title_en}</div>
                        <div className="text-[11px] text-muted">{a.title_ta}</div>
                        <p className="text-muted leading-relaxed">{a.message_en}</p>
                        <p className="text-[11px] text-muted/80 leading-relaxed">{a.message_ta}</p>
                        <div className="flex flex-wrap justify-between gap-2 pt-2 border-t border-line text-[11px] text-muted tabular-nums font-mono">
                          <span>{a.incident_id} · {a.event_type}</span>
                          <span>{a.delivery_status} (WS:{a.ws_delivered_count} FCM:{a.fcm_sent_count})</span>
                        </div>
                        {a.status !== 'ACKNOWLEDGED' ? (
                          <NexusButton
                            variant="primary"
                            onClick={async () => {
                              await api.acknowledgeHubAlert(a.alert_id)
                              setBanner(`Acknowledged ${a.alert_id}`)
                              await refreshAll()
                            }}
                          >
                            <CheckCircle2 className="w-3.5 h-3.5" /> Acknowledge Operations Alert
                          </NexusButton>
                        ) : (
                          <div className="text-[11px] text-agent">Acknowledged by {a.acknowledged_by || 'operator'}</div>
                        )}
                      </NexusCard>
                    ))}
                  </div>
                )}
              </div>

              {/* Live FIRELINE ALERT Android Companion Preview */}
              <NexusCard className="p-3.5 space-y-2.5">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
                    <Smartphone className="w-3.5 h-3.5 text-electric" />
                    FIRELINE ALERT · Mobile Preview
                  </span>
                  <NexusBadge tone={hubStatus?.hub_reachable ? 'blue' : 'amber'}>
                    {hubStatus?.hub_reachable ? 'WS Live' : 'Offline'}
                  </NexusBadge>
                </div>

                {(() => {
                  const preview = opsAlerts[0]
                  return (
                    <div className="mx-auto max-w-[270px] rounded-lg border-2 border-line bg-obsidian p-2.5 space-y-2.5 text-[11px]">
                      {/* Android Status Bar */}
                      <div className="flex items-center justify-between text-[10px] font-mono text-muted border-b border-line pb-1">
                        <span>FIRELINE ALERT</span>
                        <span>{hubStatus?.hub_reachable ? '8010 WS' : 'OFFLINE'}</span>
                      </div>

                      {preview ? (
                        <>
                          {/* System Notification Tray Card */}
                          <div
                            className={`rounded-md border p-2 space-y-1 ${
                              preview.severity === 'CRITICAL'
                                ? 'bg-critical/15 border-critical/50'
                                : 'bg-fire/12 border-fire/45'
                            }`}
                          >
                            <div className="flex items-center justify-between gap-1">
                              <span
                                className={`font-semibold text-[10px] uppercase ${
                                  preview.severity === 'CRITICAL' ? 'text-critical' : 'text-fire'
                                }`}
                              >
                                {preview.severity} · {preview.simulation_mode ? 'SIMULATION' : 'VERIFIED'}
                              </span>
                              <span className="font-mono text-[9px] text-muted">
                                {preview.timestamp.slice(11, 19)} UTC
                              </span>
                            </div>
                            <div className="font-medium text-ink leading-snug">{preview.title_en}</div>
                            <div className="text-[10px] text-muted leading-snug">{preview.title_ta}</div>
                          </div>

                          {/* App Detail Card */}
                          <div className="rounded-md bg-charcoal border border-line p-2.5 space-y-1.5">
                            <div className="flex justify-between font-mono text-[10px] text-muted">
                              <span>{preview.incident_id}</span>
                              <span>{preview.latitude.toFixed(3)}°N, {preview.longitude.toFixed(3)}°E</span>
                            </div>
                            <p className="text-[11px] text-ink/90 leading-relaxed">{preview.message_en}</p>
                            <div className="pt-1.5 border-t border-line flex items-center justify-between text-[10px] text-muted">
                              <span>Source: {preview.source}</span>
                              <span className="font-mono text-agent">{preview.status}</span>
                            </div>
                            {preview.status !== 'ACKNOWLEDGED' && (
                              <NexusButton
                                variant="primary"
                                className="w-full mt-1"
                                onClick={async () => {
                                  await api.acknowledgeHubAlert(preview.alert_id, 'android-preview', 'CONTROL_ROOM_OPERATOR')
                                  setBanner(`Acknowledged ${preview.alert_id} from mobile preview`)
                                  await refreshAll()
                                }}
                              >
                                <CheckCircle2 className="w-3 h-3" /> Acknowledge on Device
                              </NexusButton>
                            )}
                          </div>
                        </>
                      ) : (
                        <div className="rounded-md bg-charcoal border border-line p-4 text-center text-muted space-y-1">
                          <div className="font-medium text-ink">Monitoring Armed</div>
                          <p className="text-[10px]">
                            Emit a simulation incident to test live Android alert delivery and acknowledgement.
                          </p>
                        </div>
                      )}
                    </div>
                  )
                })()}
              </NexusCard>
            </div>
          )}
        </div>
      )}

      {/* SYSTEM B: COMMUNITY SUBSCRIPTIONS, GEO-MATCHING & AUTHORISATION */}
      {activeSubTab === 'community' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          {/* Left column: Voluntary Geo-Subscription + Browser Opt-In */}
          <NexusCard className="p-4 space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <h3 className="font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
                <MapPin className="w-3.5 h-3.5 text-agent" />
                Voluntary Area Subscription
              </h3>
              <NexusBadge tone={wsCommConnected ? 'cyan' : 'amber'}>
                {wsCommConnected ? 'WS /community Live' : 'WS Offline'}
              </NexusBadge>
            </div>
            <p className="text-[11px] text-muted">
              Community users opt in to named Nilgiris localities without continuous GPS tracking.
            </p>
            <input
              value={subLabel}
              onChange={(e) => setSubLabel(e.target.value)}
              placeholder="Subscriber label"
              className="w-full px-2.5 py-1.5 rounded bg-charcoal border border-line text-ink"
            />
            <select
              value={selectedLocality}
              onChange={(e) => setSelectedLocality(e.target.value)}
              className="w-full px-2.5 py-1.5 rounded bg-charcoal border border-line text-ink"
            >
              {localities.map((l) => (
                <option key={l.name} value={l.name}>
                  {l.name} ({l.kind}) — {l.lat.toFixed(3)}°N, {l.lon.toFixed(3)}°E
                </option>
              ))}
            </select>
            <div className="grid grid-cols-2 gap-2">
              <label className="space-y-1">
                <span className="text-[11px] text-muted">Radius (km)</span>
                <input
                  type="number"
                  min={0.5}
                  max={25}
                  step={0.5}
                  value={subRadius}
                  onChange={(e) => setSubRadius(Number(e.target.value))}
                  className="w-full px-2 py-1 rounded bg-charcoal border border-line text-ink"
                />
              </label>
              <label className="space-y-1">
                <span className="text-[11px] text-muted">Language</span>
                <select
                  value={subLang}
                  onChange={(e) => setSubLang(e.target.value as 'en' | 'ta' | 'both')}
                  className="w-full px-2 py-1 rounded bg-charcoal border border-line text-ink"
                >
                  <option value="both">Tamil + English</option>
                  <option value="en">English</option>
                  <option value="ta">தமிழ் (Tamil)</option>
                </select>
              </label>
            </div>
            <select
              value={subChannel}
              onChange={(e) => setSubChannel(e.target.value as 'FCM' | 'WEBSOCKET' | 'BROWSER')}
              className="w-full px-2.5 py-1.5 rounded bg-charcoal border border-line text-ink"
            >
              <option value="BROWSER">Browser Notification + WS</option>
              <option value="FCM">Android FCM Push</option>
              <option value="WEBSOCKET">WebSocket Feed</option>
            </select>
            <label className="flex items-center gap-2 text-[11px] text-muted cursor-pointer">
              <input type="checkbox" checked={subConsent} onChange={(e) => setSubConsent(e.target.checked)} />
              <span>Explicit opt-in consent granted for selected area alerts</span>
            </label>
            <NexusButton variant="primary" className="w-full" onClick={() => void handleCreateSubscription()}>
              <Users className="w-3.5 h-3.5" /> Subscribe Locality
            </NexusButton>

            <div className="pt-2 border-t border-line space-y-2">
              <div className="flex items-center justify-between text-[11px]">
                <span className="text-muted">Browser Push ({browserPerm})</span>
                <button onClick={() => void requestBrowserNotifications()} className="text-agent underline cursor-pointer flex items-center gap-1">
                  <Bell className="w-3 h-3" /> Enable Browser Alerts
                </button>
              </div>
              <div className="text-[11px] text-muted font-medium">Active Subscriptions ({subs.length})</div>
              <div className="max-h-40 overflow-y-auto space-y-1.5">
                {subs.map((s) => (
                  <div key={s.subscription_id} className="p-2 rounded bg-charcoal border border-line text-[11px]">
                    <div className="font-medium text-ink">{s.subscriber_label}</div>
                    <div className="text-muted">{s.locality_name} · R={s.radius_km} km · {s.language_pref} · {s.delivery_channel}</div>
                  </div>
                ))}
              </div>
            </div>
          </NexusCard>

          {/* Right 2 columns: Human Authorisation Queue + Geo-Match Explainability */}
          <div className="lg:col-span-2 space-y-3">
            <NexusCard className="p-3.5 flex flex-wrap items-center justify-between gap-2 text-xs">
              <div className="flex items-center gap-2">
                <Globe2 className="w-4 h-4 text-fire" />
                <span className="font-semibold text-ink">Human Authorisation Gate (System B)</span>
              </div>
              <div className="flex flex-wrap items-center gap-2">
                <input
                  value={approverId}
                  onChange={(e) => setApproverId(e.target.value)}
                  className="px-2 py-1 rounded bg-charcoal border border-line text-ink text-xs"
                  aria-label="Approver ID"
                />
                <select
                  value={approverRole}
                  onChange={(e) => setApproverRole(e.target.value as 'INCIDENT_MANAGER' | 'AUTHORISED_DUTY_OFFICER')}
                  className="px-2 py-1 rounded bg-charcoal border border-line text-ink text-xs"
                  aria-label="Approver role"
                >
                  <option value="AUTHORISED_DUTY_OFFICER">AUTHORISED_DUTY_OFFICER</option>
                  <option value="INCIDENT_MANAGER">INCIDENT_MANAGER</option>
                </select>
              </div>
            </NexusCard>

            {commAlerts.length === 0 ? (
              <NexusCard className="p-5 text-xs text-muted">
                No community warning proposals yet. Emit a simulation incident to generate a human-reviewed proposal.
              </NexusCard>
            ) : (
              commAlerts.map((c) => (
                <NexusCard key={c.alert_id} className="p-4 space-y-2.5 text-xs">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono font-semibold text-ink">{c.alert_id}</span>
                      <NexusBadge tone={c.state === 'DISPATCHED' ? 'cyan' : c.state === 'REJECTED' ? 'orange' : 'amber'}>
                        {c.state}
                      </NexusBadge>
                      {c.is_ml_prediction_only && <NexusBadge tone="amber">ML Forecast Only</NexusBadge>}
                    </div>
                    <span className="text-[11px] text-muted tabular-nums">
                      Matched Subscribers: {c.matched_count} · Impact R={c.impact_radius_km} km
                    </span>
                  </div>
                  <div className="font-medium text-ink">{c.title_en}</div>
                  <div className="text-[11px] text-muted">{c.title_ta}</div>
                  <p className="text-muted">{c.message_en}</p>
                  <p className="text-[11px] text-muted/85">{c.message_ta}</p>

                  {c.matched_subscriptions.length > 0 && (
                    <div className="p-2.5 rounded bg-charcoal border border-line space-y-1">
                      <div className="text-[11px] font-semibold text-agent">Why Subscribers Matched Impact Zone:</div>
                      {c.matched_subscriptions.map((m) => (
                        <div key={m.subscription_id} className="text-[11px] text-muted">
                          • <span className="text-ink">{m.subscriber_label}</span> ({m.locality_name}, {m.distance_km} km): {m.reason}
                        </div>
                      ))}
                    </div>
                  )}

                  <div className="flex flex-wrap items-center justify-between gap-2 pt-2 border-t border-line">
                    <div className="text-[11px] text-muted">
                      Proposed by {c.proposed_by}
                      {c.approved_by ? ` · ${c.state} by ${c.approved_by} (${c.approved_role})` : ' · Awaiting human approval'}
                    </div>
                    {(c.state === 'PROPOSED' || c.state === 'APPROVED') && (
                      <div className="flex gap-2">
                        <NexusButton variant="primary" onClick={() => void handleApprove(c.alert_id)}>
                          <CheckCircle2 className="w-3.5 h-3.5" /> Approve & Dispatch (DEMO)
                        </NexusButton>
                        <NexusButton variant="danger" onClick={() => void handleReject(c.alert_id)}>
                          <XCircle className="w-3.5 h-3.5" /> Reject
                        </NexusButton>
                      </div>
                    )}
                  </div>
                </NexusCard>
              ))
            )}
          </div>
        </div>
      )}

      {/* DELIVERY RECORDS & AUDIT LOG */}
      {activeSubTab === 'audit' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <NexusCard className="p-4 space-y-2 text-xs">
            <h3 className="font-semibold uppercase tracking-wider text-muted">Delivery Records ({deliveries.length})</h3>
            <div className="max-h-80 overflow-y-auto space-y-1.5">
              {deliveries.map((d) => (
                <div key={String(d.delivery_id)} className="p-2 rounded bg-charcoal border border-line text-[11px] space-y-0.5">
                  <div className="flex justify-between font-mono">
                    <span className="text-ink">{String(d.channel_scope)} · {String(d.transport)}</span>
                    <span className="text-agent">{String(d.status)}</span>
                  </div>
                  <div className="text-muted">Alert {String(d.alert_id)} → {String(d.recipient_ref)} (Attempt #{String(d.attempt_count)})</div>
                  {Boolean(d.error_detail) && <div className="text-amber-300">{String(d.error_detail)}</div>}
                </div>
              ))}
            </div>
          </NexusCard>
          <NexusCard className="p-4 space-y-2 text-xs">
            <h3 className="font-semibold uppercase tracking-wider text-muted">Authorisation & Security Audit Log ({audits.length})</h3>
            <div className="max-h-80 overflow-y-auto space-y-1.5">
              {audits.map((a) => (
                <div key={String(a.audit_id)} className="p-2 rounded bg-charcoal border border-line text-[11px] space-y-0.5">
                  <div className="flex justify-between">
                    <span className="font-semibold text-ink">{String(a.action)}</span>
                    <span className="text-muted">{String(a.created_at).slice(0, 19).replace('T', ' ')}</span>
                  </div>
                  <div className="text-muted">Actor: {String(a.actor)} ({String(a.actor_role)}) · Target: {String(a.target_id)}</div>
                  <div className="text-muted/80">{String(a.detail)}</div>
                </div>
              ))}
            </div>
          </NexusCard>
        </div>
      )}
    </div>
  )
}
