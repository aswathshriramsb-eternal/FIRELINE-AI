import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from 'react'
import { api } from '../api'
import type { SimulationState, StaticForestData } from '../types'

export type PhoneScreen = 'lock' | 'drawer' | 'home' | 'detail'
export type PhoneCategory = 'operations' | 'community'
export type OpsEventKind =
  | 'FIRE_DETECTED'
  | 'INTENSITY_INCREASED'
  | 'SPREAD_UPDATED'
  | 'TEAM_ASSIGNED'
  | 'RESOURCE_SHORTAGE'
  | 'INCIDENT_CONTAINED'
  | 'TEST_ALERT'
export type CommunityEventKind =
  | 'NEARBY_FIRE'
  | 'AFFECTED_AREA'
  | 'EVACUATION_ADVISORY'
  | 'SAFETY_INFO'

export interface VirtualPhoneNotification {
  id: string
  dedupKey: string
  incidentId: string
  category: PhoneCategory
  eventType: OpsEventKind | CommunityEventKind
  severity: 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL'
  title: string
  titleTa?: string
  body: string
  bodyTa?: string
  locationName: string
  latitude: number
  longitude: number
  timestamp: string
  source: string
  simulationMode: boolean
  isDemoAdvisory: boolean
  acknowledged: boolean
  acknowledgedBy?: string | null
  deliveredVia: 'WEBSOCKET' | 'API_SYNC' | 'DEMO_FALLBACK'
  affectedAreaText?: string
}

export type BackendLinkStatus = 'LIVE_WS' | 'API_ONLY' | 'DEMO_MODE' | 'DISCONNECTED'

interface PersistedPhoneState {
  screen: PhoneScreen
  category: PhoneCategory
  selectedId: string | null
  notifications: VirtualPhoneNotification[]
  unreadIds: string[]
  lastSimSignature: string | null
}

const STORAGE_KEY = 'fireline_virtual_phone_state_v1'
const MAX_STORED_NOTIFS = 60

const DEFAULT_PERSISTED: PersistedPhoneState = {
  screen: 'lock',
  category: 'operations',
  selectedId: null,
  notifications: [],
  unreadIds: [],
  lastSimSignature: null,
}

function loadPersistedState(): PersistedPhoneState {
  if (typeof window === 'undefined') return DEFAULT_PERSISTED
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY)
    if (!raw) return DEFAULT_PERSISTED
    const parsed = JSON.parse(raw) as Partial<PersistedPhoneState>
    return {
      screen: parsed.screen ?? 'lock',
      category: parsed.category ?? 'operations',
      selectedId: parsed.selectedId ?? null,
      notifications: Array.isArray(parsed.notifications) ? parsed.notifications.slice(0, MAX_STORED_NOTIFS) : [],
      unreadIds: Array.isArray(parsed.unreadIds) ? parsed.unreadIds : [],
      lastSimSignature: typeof parsed.lastSimSignature === 'string' ? parsed.lastSimSignature : null,
    }
  } catch {
    return DEFAULT_PERSISTED
  }
}

function normSeverity(raw: string | undefined): VirtualPhoneNotification['severity'] {
  const s = String(raw || 'MODERATE').toUpperCase()
  if (s === 'CRITICAL' || s === 'HIGH' || s === 'MODERATE' || s === 'LOW') return s
  return 'MODERATE'
}

interface VirtualPhoneContextValue {
  screen: PhoneScreen
  category: PhoneCategory
  selectedId: string | null
  selectedNotification: VirtualPhoneNotification | null
  notifications: VirtualPhoneNotification[]
  unreadCount: number
  unreadIds: string[]
  linkStatus: BackendLinkStatus
  wsOpsConnected: boolean
  wsCommConnected: boolean
  hubReachable: boolean
  busy: boolean
  lastError: string | null
  lastBanner: string | null
  setScreen: (screen: PhoneScreen) => void
  setCategory: (category: PhoneCategory) => void
  openNotification: (id: string) => void
  openLatestNotification: () => void
  viewIncidentDetails: () => void
  acknowledgeNotification: (id: string) => Promise<void>
  triggerSimulatedFire: (opts?: { lat?: number; lon?: number; locationName?: string }) => Promise<void>
  sendTestNotification: (categoryOverride?: PhoneCategory) => Promise<void>
  clearHistory: () => void
  resetDemo: () => void
  dismissBanner: () => void
  syncWithSimulation: (sim: SimulationState, staticData: StaticForestData | null) => void
}

const VirtualPhoneContext = createContext<VirtualPhoneContextValue | null>(null)

export function VirtualPhoneProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<PersistedPhoneState>(() => loadPersistedState())
  const [hubReachable, setHubReachable] = useState(false)
  const [mainReachable, setMainReachable] = useState(true)
  const [wsOpsConnected, setWsOpsConnected] = useState(false)
  const [wsCommConnected, setWsCommConnected] = useState(false)
  const [hubUrl, setHubUrl] = useState<string>('http://127.0.0.1:8010')
  const [busy, setBusy] = useState(false)
  const [lastError, setLastError] = useState<string | null>(null)
  const [lastBanner, setLastBanner] = useState<string | null>(null)

  const simSnapshotRef = useRef<{ step: number; burning: number; maxInt: number; contained: boolean; depleted: number; assigned: number }>({
    step: -1,
    burning: 0,
    maxInt: 0,
    contained: false,
    depleted: 0,
    assigned: 0,
  })

  // Persist shared phone state continuously to localStorage across route transitions & page reloads
  useEffect(() => {
    try {
      window.localStorage.setItem(STORAGE_KEY, JSON.stringify(state))
    } catch {
      // ignore storage quota issues
    }
  }, [state])

  const appendNotifications = useCallback((incoming: VirtualPhoneNotification[], markUnread = true) => {
    if (incoming.length === 0) return
    setState((prev) => {
      const seenKeys = new Set(prev.notifications.map((n) => n.dedupKey))
      const seenIds = new Set(prev.notifications.map((n) => n.id))
      const fresh = incoming.filter((item) => !seenKeys.has(item.dedupKey) && !seenIds.has(item.id))
      if (fresh.length === 0) return prev
      const nextList = [...fresh, ...prev.notifications].slice(0, MAX_STORED_NOTIFS)
      const nextUnread = markUnread
        ? Array.from(new Set([...fresh.map((f) => f.id), ...prev.unreadIds]))
        : prev.unreadIds
      return {
        ...prev,
        notifications: nextList,
        unreadIds: nextUnread,
      }
    })
  }, [])

  // Initial + periodic backend status & history sync (single app-level instance; never re-runs on route change)
  const syncFromBackend = useCallback(async () => {
    try {
      const status = await api.getNotificationsStatus()
      setMainReachable(true)
      const reachable = Boolean(status.hub_reachable)
      setHubReachable(reachable)
      const resolvedUrl = String(status.public_hub_url || status.hub_url || 'http://127.0.0.1:8010')
      setHubUrl(resolvedUrl)

      if (!reachable) return

      const [opsRaw, commRaw] = await Promise.all([
        api.getOperationsAlerts().catch(() => []),
        api.getCommunityAlerts().catch(() => []),
      ])

      const mappedOps: VirtualPhoneNotification[] = (opsRaw as Array<Record<string, unknown>>).map((a) => ({
        id: String(a.alert_id),
        dedupKey: `ops:${String(a.alert_id)}`,
        incidentId: String(a.incident_id ?? 'INC-SIM'),
        category: 'operations',
        eventType: (String(a.event_type || 'FIRE_DETECTED') as OpsEventKind),
        severity: normSeverity(String(a.severity)),
        title: String(a.title_en || '[DEMO / SIMULATION] Operations Alert'),
        titleTa: a.title_ta ? String(a.title_ta) : undefined,
        body: String(a.message_en || ''),
        bodyTa: a.message_ta ? String(a.message_ta) : undefined,
        locationName: String(a.location_name || 'Nilgiris Sector'),
        latitude: Number(a.latitude ?? 11.382),
        longitude: Number(a.longitude ?? 76.742),
        timestamp: String(a.timestamp || new Date().toISOString()),
        source: String(a.source || 'FIRELINE_AI_SIM'),
        simulationMode: Boolean(a.simulation_mode ?? true),
        isDemoAdvisory: true,
        acknowledged: String(a.status).toUpperCase() === 'ACKNOWLEDGED',
        acknowledgedBy: a.acknowledged_by ? String(a.acknowledged_by) : null,
        deliveredVia: 'API_SYNC',
        affectedAreaText: a.affected_zone ? String(a.affected_zone) : undefined,
      }))

      const mappedComm: VirtualPhoneNotification[] = (commRaw as Array<Record<string, unknown>>)
        .filter((c) => String(c.state).toUpperCase() !== 'REJECTED')
        .map((c) => ({
          id: String(c.alert_id),
          dedupKey: `comm:${String(c.alert_id)}`,
          incidentId: String(c.incident_id ?? 'INC-SIM'),
          category: 'community',
          eventType: 'AFFECTED_AREA',
          severity: normSeverity(String(c.severity)),
          title: String(c.title_en || '[DEMO ADVISORY] Nilgiris Community Alert'),
          titleTa: c.title_ta ? String(c.title_ta) : undefined,
          body: String(c.message_en || ''),
          bodyTa: c.message_ta ? String(c.message_ta) : undefined,
          locationName: String(c.location_name || 'Ooty–Coonoor Corridor'),
          latitude: Number(c.latitude ?? 11.382),
          longitude: Number(c.longitude ?? 76.742),
          timestamp: String(c.proposed_at || new Date().toISOString()),
          source: `${String(c.source || 'FIRELINE_AI_SIM')} (${String(c.state || 'PROPOSED')})`,
          simulationMode: true,
          isDemoAdvisory: true,
          acknowledged: false,
          deliveredVia: 'API_SYNC',
          affectedAreaText: `Impact Radius ${String(c.impact_radius_km ?? 2)} km · State: ${String(c.state ?? 'PROPOSED')}`,
        }))

      // On baseline sync, keep synced items deduplicated without re-marking old items unread
      appendNotifications([...mappedOps, ...mappedComm], false)
    } catch {
      setMainReachable(false)
      setHubReachable(false)
    }
  }, [appendNotifications])

  useEffect(() => {
    void syncFromBackend()
    const timer = window.setInterval(() => {
      void syncFromBackend()
    }, 15000)
    return () => window.clearInterval(timer)
  }, [syncFromBackend])

  // Persistent App-Level WebSockets (/ws/operations and /ws/community)
  useEffect(() => {
    if (!hubReachable) {
      setWsOpsConnected(false)
      setWsCommConnected(false)
      return
    }
    const envWs = (import.meta.env.VITE_ALERT_WS_URL ?? '').trim()
    const baseWs = hubUrl.replace(/^http/, 'ws').replace(/\/+$/, '')
    if (typeof window !== 'undefined' && window.location.protocol === 'https:' && baseWs.startsWith('ws://') && !envWs) {
      return
    }

    let closed = false
    const opsWsUrl = envWs ? envWs.replace(/\/ws\/(community|operations|alerts)$/, '/ws/operations') : `${baseWs}/ws/operations`
    const commWsUrl = envWs || `${baseWs}/ws/community`

    let wsOps: WebSocket | null = null
    let wsComm: WebSocket | null = null

    try {
      wsOps = new WebSocket(opsWsUrl)
      wsOps.onopen = () => { if (!closed) setWsOpsConnected(true) }
      wsOps.onclose = () => { if (!closed) setWsOpsConnected(false) }
      wsOps.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data) as { alert?: Record<string, unknown> }
          const a = parsed?.alert
          if (!a || !a.alert_id) return
          appendNotifications(
            [
              {
                id: String(a.alert_id),
                dedupKey: `ops:${String(a.alert_id)}`,
                incidentId: String(a.incident_id ?? 'INC-SIM'),
                category: 'operations',
                eventType: (String(a.event_type || 'FIRE_DETECTED') as OpsEventKind),
                severity: normSeverity(String(a.severity)),
                title: String(a.title_en || '[DEMO / SIMULATION] Wildfire Incident'),
                titleTa: a.title_ta ? String(a.title_ta) : undefined,
                body: String(a.message_en || ''),
                bodyTa: a.message_ta ? String(a.message_ta) : undefined,
                locationName: String(a.location_name || 'Nilgiris Sector'),
                latitude: Number(a.latitude ?? 11.382),
                longitude: Number(a.longitude ?? 76.742),
                timestamp: String(a.timestamp || new Date().toISOString()),
                source: String(a.source || 'FIRELINE_AI_SIM'),
                simulationMode: Boolean(a.simulation_mode ?? true),
                isDemoAdvisory: true,
                acknowledged: String(a.status).toUpperCase() === 'ACKNOWLEDGED',
                acknowledgedBy: a.acknowledged_by ? String(a.acknowledged_by) : null,
                deliveredVia: 'WEBSOCKET',
                affectedAreaText: a.affected_zone ? String(a.affected_zone) : undefined,
              },
            ],
            true,
          )
        } catch {
          // ignore malformed frames
        }
      }
    } catch {
      setWsOpsConnected(false)
    }

    try {
      wsComm = new WebSocket(commWsUrl)
      wsComm.onopen = () => { if (!closed) setWsCommConnected(true) }
      wsComm.onclose = () => { if (!closed) setWsCommConnected(false) }
      wsComm.onmessage = (evt) => {
        try {
          const parsed = JSON.parse(evt.data) as { alert?: Record<string, unknown> }
          const c = parsed?.alert
          if (!c || !c.alert_id) return
          appendNotifications(
            [
              {
                id: String(c.alert_id),
                dedupKey: `comm:${String(c.alert_id)}`,
                incidentId: String(c.incident_id ?? 'INC-SIM'),
                category: 'community',
                eventType: 'EVACUATION_ADVISORY',
                severity: normSeverity(String(c.severity)),
                title: String(c.title_en || '[DEMO ADVISORY] Community Alert'),
                titleTa: c.title_ta ? String(c.title_ta) : undefined,
                body: String(c.message_en || ''),
                bodyTa: c.message_ta ? String(c.message_ta) : undefined,
                locationName: String(c.location_name || 'Nilgiris Locality'),
                latitude: Number(c.latitude ?? 11.382),
                longitude: Number(c.longitude ?? 76.742),
                timestamp: String(c.approved_at || c.proposed_at || new Date().toISOString()),
                source: String(c.source || 'FIRELINE_AI_SIM'),
                simulationMode: true,
                isDemoAdvisory: true,
                acknowledged: false,
                deliveredVia: 'WEBSOCKET',
                affectedAreaText: `Advisory Radius ${String(c.impact_radius_km ?? 2)} km`,
              },
            ],
            true,
          )
        } catch {
          // ignore malformed frames
        }
      }
    } catch {
      setWsCommConnected(false)
    }

    return () => {
      closed = true
      wsOps?.close()
      wsComm?.close()
    }
  }, [appendNotifications, hubReachable, hubUrl])

  // Watch live simulation engine changes without duplicating notifications on tab switch
  const syncWithSimulation = useCallback(
    (sim: SimulationState, staticData: StaticForestData | null) => {
      const signature = `${sim.seed}:${sim.step}:${sim.contained ? 1 : 0}:${sim.metrics.burning_cells}:${Math.round(sim.metrics.max_intensity)}`
      if (state.lastSimSignature === signature) return

      const prev = simSnapshotRef.current
      const assignedCount = sim.units.filter((u) => u.target !== null).length
      const depletedCount = sim.units.filter((u) => u.charges === 0).length
      const centerLat = Number(staticData?.geo?.meta?.study_area?.center_latlon?.[0] ?? 11.382)
      const centerLon = Number(staticData?.geo?.meta?.study_area?.center_latlon?.[1] ?? 76.742)
      const isInitialBaseline = prev.step === -1

      const eventsToPush: VirtualPhoneNotification[] = []
      const nowIso = new Date().toISOString()

      if (!isInitialBaseline && sim.step !== prev.step) {
        if (sim.metrics.burning_cells > 0 && prev.burning === 0) {
          eventsToPush.push({
            id: `SIM-OPS-DETECT-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:FIRE_DETECTED`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'operations',
            eventType: 'FIRE_DETECTED',
            severity: 'HIGH',
            title: `[DEMO / SIMULATION] Fire Detected · Step ${sim.step}`,
            body: `${sim.metrics.burning_cells} active burning cells detected across 6.4×6.4 km grid (${sim.metrics.burned_ha.toFixed(1)} ha).`,
            locationName: 'Ooty–Coonoor Study Sector',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'SIMULATION_ENGINE',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
          })
        } else if (sim.metrics.burning_cells >= prev.burning + 4 || sim.metrics.max_intensity >= prev.maxInt + 18) {
          eventsToPush.push({
            id: `SIM-OPS-INT-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:INTENSITY`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'operations',
            eventType: 'INTENSITY_INCREASED',
            severity: sim.metrics.burning_cells >= 15 ? 'CRITICAL' : 'HIGH',
            title: `[DEMO / SIMULATION] Fire Intensity Increased`,
            body: `Active front expanded to ${sim.metrics.burning_cells} cells (peak intensity ${Math.round(sim.metrics.max_intensity)}). Wind ${sim.weather.speed_ms.toFixed(1)} m/s → ${Math.round(sim.weather.to_deg)}°.`,
            locationName: 'Ooty–Coonoor Corridor',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'SIMULATION_ENGINE',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
          })
        }

        if (assignedCount > 0 && prev.assigned === 0) {
          eventsToPush.push({
            id: `SIM-OPS-TEAM-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:TEAM`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'operations',
            eventType: 'TEAM_ASSIGNED',
            severity: 'MODERATE',
            title: `[DEMO / SIMULATION] Firefighting Teams Assigned`,
            body: `${assignedCount} autonomous unit(s) dispatched under ${sim.strategy.toUpperCase()} containment strategy.`,
            locationName: 'Tactical Dispatch Grid',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'MODEL_05_DISPATCH',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
          })
        }

        if (depletedCount > prev.depleted) {
          eventsToPush.push({
            id: `SIM-OPS-SHORT-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:SHORTAGE`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'operations',
            eventType: 'RESOURCE_SHORTAGE',
            severity: 'HIGH',
            title: `[DEMO / SIMULATION] Suppression Resource Shortage`,
            body: `${depletedCount} unit(s) depleted suppressant charges and routing back to Depot for refill.`,
            locationName: 'Command Depot Sector',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'RESOURCE_MONITOR',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
          })
        }

        if (sim.contained && !prev.contained) {
          eventsToPush.push({
            id: `SIM-OPS-CONT-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:CONTAINED`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'operations',
            eventType: 'INCIDENT_CONTAINED',
            severity: 'LOW',
            title: `[DEMO / SIMULATION] Incident Contained at Step ${sim.step}`,
            body: `Active flames suppressed across 64×64 grid. Final burned footprint: ${sim.metrics.burned_km2.toFixed(2)} km².`,
            locationName: 'Ooty–Coonoor Study Grid',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'SIMULATION_ENGINE',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
          })
        }

        if (sim.step > 0 && sim.step % 3 === 0 && sim.metrics.burning_cells >= 4) {
          eventsToPush.push({
            id: `SIM-COMM-ADV-${sim.seed}-S${sim.step}`,
            dedupKey: `sim:${sim.seed}:S${sim.step}:COMM_ADVISORY`,
            incidentId: `INC-SIM-S${sim.step}`,
            category: 'community',
            eventType: sim.metrics.burning_cells >= 15 ? 'EVACUATION_ADVISORY' : 'AFFECTED_AREA',
            severity: sim.metrics.burning_cells >= 15 ? 'HIGH' : 'MODERATE',
            title: '[DEMO / SIMULATION] Community Advisory · Nearby Active Fire',
            titleTa: '[மாதிரி எச்சரிக்கை] அருகிலுள்ள வனத்தீ முன்னெச்சரிக்கை',
            body: `Demonstration advisory only: Simulated fire zone at T+${sim.time_min}m (${sim.metrics.burned_ha.toFixed(1)} ha). Keep ghat roads clear for emergency units.`,
            bodyTa: 'மாதிரி அறிவிப்பு: தீயணைப்பு வாகனங்களுக்கு வழிவிடவும். இது அதிகாரப்பூர்வ பொது எச்சரிக்கை அல்ல.',
            locationName: 'Ketti / Coonoor Corridor (Demo)',
            latitude: centerLat,
            longitude: centerLon,
            timestamp: nowIso,
            source: 'COMMUNITY_DEMO_ADVISORY',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: 'DEMO_FALLBACK',
            affectedAreaText: 'Simulated Advisory Zone (Not Official Broadcast)',
          })
        }
      }

      simSnapshotRef.current = {
        step: sim.step,
        burning: sim.metrics.burning_cells,
        maxInt: sim.metrics.max_intensity,
        contained: sim.contained,
        depleted: depletedCount,
        assigned: assignedCount,
      }

      setState((curr) => ({ ...curr, lastSimSignature: signature }))
      if (eventsToPush.length > 0) {
        appendNotifications(eventsToPush, true)
      }
    },
    [appendNotifications, hubReachable, state.lastSimSignature],
  )

  const setScreen = useCallback((screen: PhoneScreen) => {
    setState((prev) => ({ ...prev, screen }))
  }, [])

  const setCategory = useCallback((category: PhoneCategory) => {
    setState((prev) => ({ ...prev, category }))
  }, [])

  const openNotification = useCallback((id: string) => {
    setState((prev) => {
      const target = prev.notifications.find((n) => n.id === id)
      return {
        ...prev,
        selectedId: id,
        category: target?.category ?? prev.category,
        screen: 'detail',
        unreadIds: prev.unreadIds.filter((uid) => uid !== id),
      }
    })
  }, [])

  const openLatestNotification = useCallback(() => {
    setState((prev) => {
      const candidate =
        prev.notifications.find((n) => n.category === prev.category) ?? prev.notifications[0]
      if (!candidate) return { ...prev, screen: 'drawer' }
      return {
        ...prev,
        selectedId: candidate.id,
        category: candidate.category,
        screen: 'detail',
        unreadIds: prev.unreadIds.filter((uid) => uid !== candidate.id),
      }
    })
  }, [])

  const viewIncidentDetails = useCallback(() => {
    setState((prev) => {
      const candidate =
        prev.notifications.find((n) => n.id === prev.selectedId) ?? prev.notifications[0]
      if (!candidate) return { ...prev, screen: 'home' }
      return {
        ...prev,
        selectedId: candidate.id,
        screen: 'detail',
        unreadIds: prev.unreadIds.filter((uid) => uid !== candidate.id),
      }
    })
  }, [])

  const acknowledgeNotification = useCallback(async (id: string) => {
    setLastError(null)
    const target = state.notifications.find((n) => n.id === id)
    const isBackendPersisted = !id.startsWith('TEST-') && !id.startsWith('SIM-') && !id.startsWith('DEMO-')
    if (
      target &&
      isBackendPersisted &&
      (target.deliveredVia === 'WEBSOCKET' || target.deliveredVia === 'API_SYNC') &&
      target.category === 'operations'
    ) {
      try {
        await api.acknowledgeHubAlert(id, 'judge-virtual-phone', 'CONTROL_ROOM_OPERATOR')
      } catch (e) {
        setLastError(String(e))
      }
    }
    setState((prev) => ({
      ...prev,
      notifications: prev.notifications.map((n) =>
        n.id === id ? { ...n, acknowledged: true, acknowledgedBy: 'judge-virtual-phone' } : n,
      ),
      unreadIds: prev.unreadIds.filter((uid) => uid !== id),
    }))
    setLastBanner(`Acknowledged ${id} on virtual smartphone`)
  }, [state.notifications])

  const triggerSimulatedFire = useCallback(
    async (opts?: { lat?: number; lon?: number; locationName?: string }) => {
      setBusy(true)
      setLastError(null)
      const loc = opts?.locationName || 'Doddabetta Ridge · Ooty–Coonoor Sector'
      try {
        const res = await api.dispatchSimulationIncident({
          event_type: 'FIRE_IGNITION',
          location_name: loc,
          dispatch_operations: true,
          create_community_proposal: true,
        })
        const errs = (res.errors as string[] | undefined) || []
        const ops = res.operations_alert as Record<string, unknown> | undefined
        const commProp = (res.community_proposal as Record<string, unknown> | undefined)?.alert as
          | Record<string, unknown>
          | undefined

        const created: VirtualPhoneNotification[] = []
        if (ops?.alert_id) {
          created.push({
            id: String(ops.alert_id),
            dedupKey: `ops:${String(ops.alert_id)}`,
            incidentId: String(res.incident_id || ops.incident_id || 'INC-SIM'),
            category: 'operations',
            eventType: 'FIRE_DETECTED',
            severity: normSeverity(String(ops.severity)),
            title: String(ops.title_en || '[DEMO / SIMULATION] Wildfire Incident'),
            titleTa: ops.title_ta ? String(ops.title_ta) : undefined,
            body: String(ops.message_en || ''),
            bodyTa: ops.message_ta ? String(ops.message_ta) : undefined,
            locationName: String(ops.location_name || loc),
            latitude: Number(ops.latitude ?? opts?.lat ?? 11.382),
            longitude: Number(ops.longitude ?? opts?.lon ?? 76.742),
            timestamp: String(ops.timestamp || new Date().toISOString()),
            source: String(ops.source || 'FIRELINE_AI_SIM'),
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: wsOpsConnected ? 'WEBSOCKET' : 'API_SYNC',
          })
        }
        if (commProp?.alert_id) {
          created.push({
            id: String(commProp.alert_id),
            dedupKey: `comm:${String(commProp.alert_id)}`,
            incidentId: String(res.incident_id || commProp.incident_id || 'INC-SIM'),
            category: 'community',
            eventType: 'NEARBY_FIRE',
            severity: normSeverity(String(commProp.severity)),
            title: String(commProp.title_en || '[DEMO ADVISORY] Nearby Fire Alert'),
            titleTa: commProp.title_ta ? String(commProp.title_ta) : undefined,
            body: String(commProp.message_en || ''),
            bodyTa: commProp.message_ta ? String(commProp.message_ta) : undefined,
            locationName: String(commProp.location_name || loc),
            latitude: Number(commProp.latitude ?? opts?.lat ?? 11.382),
            longitude: Number(commProp.longitude ?? opts?.lon ?? 76.742),
            timestamp: String(commProp.proposed_at || new Date().toISOString()),
            source: 'COMMUNITY_PROPOSAL (DEMO)',
            simulationMode: true,
            isDemoAdvisory: true,
            acknowledged: false,
            deliveredVia: 'API_SYNC',
            affectedAreaText: 'Awaiting Duty Officer Approval · Demo Only',
          })
        }

        if (created.length > 0) {
          appendNotifications(created, true)
          setState((prev) => ({
            ...prev,
            screen: prev.screen === 'detail' ? 'home' : prev.screen,
          }))
          setLastBanner(`Simulated fire dispatched (${String(res.incident_id)}) to virtual smartphone.`)
        } else if (errs.length > 0) {
          throw new Error(errs.join(' | '))
        }
      } catch (e) {
        // Explicit, honest DEMO MODE fallback when Alert Hub / backend is offline
        const id = `DEMO-FIRE-${Date.now().toString().slice(-6)}`
        const demoOps: VirtualPhoneNotification = {
          id,
          dedupKey: `demo:${id}`,
          incidentId: `INC-${id}`,
          category: 'operations',
          eventType: 'FIRE_DETECTED',
          severity: 'CRITICAL',
          title: '[DEMO / SIMULATION] Simulated Wildfire Ignition',
          body: `[DEMO MODE — Backend Hub offline] Ignition reported near ${loc}. Wind/slope spread risk elevated.`,
          locationName: loc,
          latitude: opts?.lat ?? 11.382,
          longitude: opts?.lon ?? 76.742,
          timestamp: new Date().toISOString(),
          source: 'BROWSER_DEMO_MODE',
          simulationMode: true,
          isDemoAdvisory: true,
          acknowledged: false,
          deliveredVia: 'DEMO_FALLBACK',
        }
        appendNotifications([demoOps], true)
        setLastError(`Backend Alert Hub unavailable — generated local DEMO MODE alert (${String(e).slice(0, 80)})`)
      } finally {
        setBusy(false)
      }
    },
    [appendNotifications, wsOpsConnected],
  )

  const sendTestNotification = useCallback(
    async (categoryOverride?: PhoneCategory) => {
      const cat = categoryOverride ?? state.category
      setBusy(true)
      setLastError(null)
      const nowIso = new Date().toISOString()
      const stamp = Date.now().toString().slice(-5)

      try {
        if (cat === 'operations' && hubReachable) {
          try {
            const res = await api.dispatchSimulationIncident({
              event_type: 'SPREAD_FORECAST',
              location_name: 'Ketti Telemetry Relay (Test)',
              custom_message: `[DEMO / SIMULATION] Judge verification test notification #${stamp}`,
              dispatch_operations: true,
              create_community_proposal: false,
            })
            const ops = res.operations_alert as Record<string, unknown> | undefined
            if (ops?.alert_id) {
              const aid = String(ops.alert_id)
              appendNotifications(
                [
                  {
                    id: aid,
                    dedupKey: `ops:${aid}`,
                    incidentId: String(res.incident_id || ops.incident_id || `INC-TEST-${stamp}`),
                    category: 'operations',
                    eventType: 'SPREAD_UPDATED',
                    severity: normSeverity(String(ops.severity)),
                    title: String(ops.title_en || '[DEMO / SIMULATION] Operations Channel Test'),
                    titleTa: ops.title_ta ? String(ops.title_ta) : undefined,
                    body: String(ops.message_en || `Test notification #${stamp} verified over FIRELINE pipeline.`),
                    bodyTa: ops.message_ta ? String(ops.message_ta) : undefined,
                    locationName: String(ops.location_name || 'Ketti Telemetry Relay (Test)'),
                    latitude: Number(ops.latitude ?? 11.376),
                    longitude: Number(ops.longitude ?? 76.738),
                    timestamp: String(ops.timestamp || nowIso),
                    source: String(ops.source || 'FIRELINE_AI_SIM'),
                    simulationMode: true,
                    isDemoAdvisory: true,
                    acknowledged: false,
                    deliveredVia: wsOpsConnected ? 'WEBSOCKET' : 'API_SYNC',
                  },
                ],
                true,
              )
              setLastBanner(`Test operations notification ${aid} sent.`)
              return
            }
          } catch {
            // fall through cleanly to explicit local demo test notification
          }
        }

        const id = `TEST-${cat.toUpperCase()}-${stamp}`
        appendNotifications(
          [
            {
              id,
              dedupKey: `test:${id}`,
              incidentId: `INC-TEST-${stamp}`,
              category: cat,
              eventType: cat === 'community' ? 'SAFETY_INFO' : 'SPREAD_UPDATED',
              severity: cat === 'community' ? 'MODERATE' : 'HIGH',
              title:
                cat === 'community'
                  ? '[DEMO / SIMULATION] Community Safety Information Test'
                  : '[DEMO / SIMULATION] Spread Forecast Update Test',
              titleTa: cat === 'community' ? '[மாதிரி சோதனை] சமூக பாதுகாப்பு தகவல்' : undefined,
              body:
                cat === 'community'
                  ? 'Sample safety information advisory for Udhagamandalam & Coonoor subscribers (demonstration only — not an official public alert).'
                  : 'Sample 30-minute fire spread prediction refresh pushed to Control Room & Response Teams.',
              bodyTa:
                cat === 'community'
                  ? 'இது கல்வி மற்றும் Hackathon செயல்விளக்க சோதனை செய்தி மட்டுமே.'
                  : undefined,
              locationName: cat === 'community' ? 'Udhagamandalam Zone' : 'Coonoor Sector B',
              latitude: 11.401,
              longitude: 76.735,
              timestamp: nowIso,
              source: hubReachable ? 'SIMULATION_CHANNEL_TEST' : 'DEMO_MODE_LOCAL',
              simulationMode: true,
              isDemoAdvisory: true,
              acknowledged: false,
              deliveredVia: hubReachable ? 'API_SYNC' : 'DEMO_FALLBACK',
            },
          ],
          true,
        )
        setLastBanner(`Test ${cat} notification (${id}) displayed on virtual phone.`)
      } finally {
        setBusy(false)
      }
    },
    [appendNotifications, hubReachable, state.category, wsOpsConnected],
  )

  const clearHistory = useCallback(() => {
    setState((prev) => ({
      ...prev,
      notifications: [],
      unreadIds: [],
      selectedId: null,
      screen: prev.screen === 'detail' ? 'home' : prev.screen,
    }))
    setLastBanner('Cleared virtual smartphone notification history.')
  }, [])

  const resetDemo = useCallback(() => {
    simSnapshotRef.current = { step: -1, burning: 0, maxInt: 0, contained: false, depleted: 0, assigned: 0 }
    setState({
      ...DEFAULT_PERSISTED,
    })
    setBusy(false)
    setLastError(null)
    setLastBanner('Virtual smartphone reset to initial Android Lock Screen.')
    void syncFromBackend()
  }, [syncFromBackend])

  const linkStatus: BackendLinkStatus = useMemo(() => {
    if (!mainReachable) return 'DISCONNECTED'
    if (hubReachable && (wsOpsConnected || wsCommConnected)) return 'LIVE_WS'
    if (hubReachable) return 'API_ONLY'
    return 'DEMO_MODE'
  }, [hubReachable, mainReachable, wsCommConnected, wsOpsConnected])

  const selectedNotification = useMemo(
    () => state.notifications.find((n) => n.id === state.selectedId) ?? null,
    [state.notifications, state.selectedId],
  )

  const value: VirtualPhoneContextValue = {
    screen: state.screen,
    category: state.category,
    selectedId: state.selectedId,
    selectedNotification,
    notifications: state.notifications,
    unreadCount: state.unreadIds.length,
    unreadIds: state.unreadIds,
    linkStatus,
    wsOpsConnected,
    wsCommConnected,
    hubReachable,
    busy,
    lastError,
    lastBanner,
    setScreen,
    setCategory,
    openNotification,
    openLatestNotification,
    viewIncidentDetails,
    acknowledgeNotification,
    triggerSimulatedFire,
    sendTestNotification,
    clearHistory,
    resetDemo,
    dismissBanner: () => setLastBanner(null),
    syncWithSimulation,
  }

  return <VirtualPhoneContext.Provider value={value}>{children}</VirtualPhoneContext.Provider>
}

export function useVirtualPhone(): VirtualPhoneContextValue {
  const ctx = useContext(VirtualPhoneContext)
  if (!ctx) {
    throw new Error('useVirtualPhone must be used within VirtualPhoneProvider')
  }
  return ctx
}
