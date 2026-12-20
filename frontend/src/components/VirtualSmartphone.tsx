import { useEffect, useMemo, useState } from 'react'
import {
  AlertTriangle,
  ArrowLeft,
  Battery,
  Bell,
  CheckCircle2,
  ChevronDown,
  ChevronLeft,
  Flame,
  Home,
  Lock,
  MapPin,
  Radio,
  ShieldAlert,
  ShieldCheck,
  Square,
  Unlock,
  Users,
  Wifi,
  WifiOff,
} from 'lucide-react'
import {
  useVirtualPhone,
  type PhoneCategory,
  type PhoneScreen,
  type VirtualPhoneNotification,
} from '../context/VirtualPhoneContext'

function severityBarColor(sev: VirtualPhoneNotification['severity']): string {
  if (sev === 'CRITICAL') return 'border-l-[#D95757]'
  if (sev === 'HIGH') return 'border-l-[#E58A42]'
  if (sev === 'MODERATE') return 'border-l-[#3677B8]'
  return 'border-l-[#D5E2EC]'
}

function severityPillStyle(sev: VirtualPhoneNotification['severity']): string {
  if (sev === 'CRITICAL') return 'bg-critical/15 border-critical/50 text-critical'
  if (sev === 'HIGH') return 'bg-fire/15 border-fire/50 text-fire'
  if (sev === 'MODERATE') return 'bg-electric/15 border-electric/50 text-agent'
  return 'bg-charcoal border-line text-agent'
}

function formatShortTime(iso: string): string {
  if (!iso || iso.length < 16) return 'Now'
  return iso.slice(11, 16)
}

export function VirtualSmartphone({ compact = false }: { compact?: boolean }) {
  const {
    screen,
    category,
    selectedNotification,
    notifications,
    unreadIds,
    unreadCount,
    linkStatus,
    wsOpsConnected,
    wsCommConnected,
    setScreen,
    setCategory,
    openNotification,
    acknowledgeNotification,
    clearHistory,
  } = useVirtualPhone()

  const [clockText, setClockText] = useState(() => {
    const d = new Date()
    return `${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`
  })
  const [dateText, setDateText] = useState(() =>
    new Date().toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }),
  )

  useEffect(() => {
    const t = window.setInterval(() => {
      const d = new Date()
      setClockText(`${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}`)
      setDateText(d.toLocaleDateString(undefined, { weekday: 'short', month: 'short', day: 'numeric' }))
    }, 30000)
    return () => window.clearInterval(t)
  }, [])

  const unreadSet = useMemo(() => new Set(unreadIds), [unreadIds])
  const filteredFeed = useMemo(
    () => notifications.filter((n) => n.category === category),
    [category, notifications],
  )
  const opsCount = useMemo(() => notifications.filter((n) => n.category === 'operations').length, [notifications])
  const commCount = useMemo(() => notifications.filter((n) => n.category === 'community').length, [notifications])

  const statusLabel =
    linkStatus === 'LIVE_WS'
      ? 'LIVE WS'
      : linkStatus === 'API_ONLY'
        ? 'API SYNC'
        : linkStatus === 'DEMO_MODE'
          ? 'DEMO MODE'
          : 'DISCONNECTED'

  const statusColor =
    linkStatus === 'LIVE_WS'
      ? 'text-agent'
      : linkStatus === 'API_ONLY'
        ? 'text-electric'
        : linkStatus === 'DEMO_MODE'
          ? 'text-fire'
          : 'text-critical'

  const frameHeight = compact ? 'h-[540px]' : 'h-[615px]'

  const handleBack = () => {
    if (screen === 'detail') setScreen('home')
    else if (screen === 'drawer') setScreen('home')
    else if (screen === 'home') setScreen('lock')
  }

  return (
    <div className="relative mx-auto w-[318px] select-none" data-testid="virtual-android-phone">
      {/* Side hardware buttons (volume + power) */}
      <div className="absolute -right-[4px] top-28 w-[3px] h-12 rounded-r bg-[#36495C]" aria-hidden="true" />
      <div className="absolute -right-[4px] top-44 w-[3px] h-8 rounded-r bg-[#36495C]" aria-hidden="true" />
      <div className="absolute -left-[4px] top-32 w-[3px] h-10 rounded-l bg-[#36495C]" aria-hidden="true" />

      {/* Outer Anodized Android Bezel */}
      <div className="rounded-[34px] bg-[#16202B] border-2 border-[#344658] p-2.5 shadow-xl">
        {/* Inner AMOLED Display */}
        <div
          className={`${frameHeight} rounded-[26px] bg-obsidian border border-line overflow-hidden flex flex-col relative`}
        >
          {/* Top Punch-Hole Camera & Status Bar */}
          <div className="shrink-0 px-4 pt-2 pb-1.5 bg-charcoal border-b border-line flex items-center justify-between text-[10px] font-mono text-ink">
            <div className="flex items-center gap-1.5">
              <span>{clockText}</span>
              <span className={`text-[9px] font-semibold ${statusColor}`}>• {statusLabel}</span>
            </div>

            {/* Front Camera Punch-hole */}
            <div className="w-2.5 h-2.5 rounded-full bg-[#090E14] border border-[#2B3B4C]" aria-hidden="true" />

            <div className="flex items-center gap-1.5 text-muted">
              <span className="text-[9px]">5G</span>
              {linkStatus === 'DISCONNECTED' ? (
                <WifiOff className="w-3 h-3 text-critical" />
              ) : (
                <Wifi className="w-3 h-3 text-agent" />
              )}
              <div className="flex items-center gap-0.5">
                <Battery className="w-3.5 h-3.5 text-ink" />
                <span className="text-[9px] text-ink">94%</span>
              </div>
            </div>
          </div>

          {/* Interactive Screen Switcher Strip (Quick Demo State Indicator) */}
          <div className="shrink-0 px-3 py-1 bg-[#15202B] border-b border-line/80 flex items-center justify-between text-[10px]">
            <button
              onClick={() => setScreen(screen === 'drawer' ? 'home' : 'drawer')}
              className="inline-flex items-center gap-1 text-muted hover:text-ink cursor-pointer"
              title="Pull down Android notification shade"
            >
              <ChevronDown className="w-3 h-3 text-electric" />
              <span>{screen === 'drawer' ? 'Close Shade' : 'Notification Shade'}</span>
            </button>
            <div className="flex items-center gap-1 font-mono text-[9px] text-muted">
              <span>{unreadCount} unread</span>
              <span>·</span>
              <span className="uppercase text-agent">{screen}</span>
            </div>
          </div>

          {/* SCREEN CONTENT AREA */}
          <div className="flex-1 min-h-0 flex flex-col overflow-hidden transition-opacity duration-150">
            {/* 1. ANDROID LOCK SCREEN */}
            {screen === 'lock' && (
              <div className="flex-1 min-h-0 flex flex-col justify-between p-3.5 bg-[#101820] overflow-y-auto">
                <div className="text-center pt-3 pb-2 space-y-1">
                  <div className="inline-flex items-center gap-1 px-2 py-0.5 rounded-md bg-charcoal border border-line text-[9px] font-mono text-agent uppercase">
                    <Lock className="w-2.5 h-2.5 text-electric" />
                    FIRELINE ALERT · Armed
                  </div>
                  <div className="text-4xl font-mono font-semibold text-ink tracking-tight pt-1">
                    {clockText}
                  </div>
                  <div className="text-[11px] text-muted">{dateText} · Nilgiris Watch</div>
                </div>

                {/* Lock Screen Stacked Notification Cards */}
                <div className="space-y-2 my-2 flex-1 min-h-0 overflow-y-auto">
                  {notifications.length === 0 ? (
                    <div className="rounded-lg bg-charcoal border border-line p-3 text-center space-y-1">
                      <ShieldCheck className="w-4 h-4 text-electric mx-auto" />
                      <div className="text-[11px] font-medium text-ink">No Active Wildfire Alerts</div>
                      <p className="text-[10px] text-muted leading-snug">
                        Trigger a simulated fire or advance the twin to see real-time lock-screen delivery.
                      </p>
                    </div>
                  ) : (
                    notifications.slice(0, 3).map((n) => (
                      <button
                        key={n.id}
                        onClick={() => openNotification(n.id)}
                        className={`w-full text-left rounded-lg bg-charcoal hover:bg-panel border border-line border-l-4 ${severityBarColor(
                          n.severity,
                        )} p-2.5 space-y-1 cursor-pointer transition-colors`}
                      >
                        <div className="flex items-center justify-between gap-1 text-[9px] font-mono">
                          <span className="inline-flex items-center gap-1 text-agent uppercase">
                            <Flame className="w-2.5 h-2.5 text-fire" />
                            FIRELINE · {n.category === 'operations' ? 'OPS' : 'COMM DEMO'}
                          </span>
                          <span className="text-muted">{formatShortTime(n.timestamp)}</span>
                        </div>
                        <div className="text-[11px] font-medium text-ink leading-snug line-clamp-1">
                          {n.title}
                        </div>
                        <div className="text-[10px] text-muted leading-snug line-clamp-2">{n.body}</div>
                      </button>
                    ))
                  )}
                </div>

                <div className="pt-2 border-t border-line flex items-center gap-2">
                  <button
                    onClick={() => setScreen('home')}
                    className="flex-1 py-2 rounded-md bg-electric hover:bg-[#4386C9] text-[#F2F4F5] text-[11px] font-medium inline-flex items-center justify-center gap-1.5 cursor-pointer transition-colors"
                  >
                    <Unlock className="w-3.5 h-3.5" />
                    Open FIRELINE ALERT
                  </button>
                  <button
                    onClick={() => setScreen('drawer')}
                    aria-label="Open Notification Drawer"
                    className="px-2.5 py-2 rounded-md bg-charcoal hover:bg-panel border border-line text-agent text-[11px] inline-flex items-center justify-center gap-1 cursor-pointer"
                  >
                    <Bell className="w-3.5 h-3.5" />
                    {unreadCount}
                  </button>
                </div>
              </div>
            )}

            {/* 2. ANDROID NOTIFICATION DRAWER */}
            {screen === 'drawer' && (
              <div className="flex-1 min-h-0 flex flex-col bg-[#141E28]">
                {/* Quick Settings Tiles */}
                <div className="p-2.5 bg-charcoal border-b border-line space-y-2">
                  <div className="grid grid-cols-3 gap-1.5 text-[10px]">
                    <div
                      className={`px-2 py-1.5 rounded-md border flex items-center gap-1 ${
                        linkStatus === 'LIVE_WS'
                          ? 'bg-electric/20 border-electric/50 text-ink'
                          : 'bg-obsidian border-line text-muted'
                      }`}
                    >
                      <Radio className="w-3 h-3 text-agent shrink-0" />
                      <span className="truncate font-mono">{statusLabel}</span>
                    </div>
                    <button
                      onClick={() => {
                        setCategory('operations')
                        setScreen('home')
                      }}
                      className="px-2 py-1.5 rounded-md bg-obsidian border border-line hover:border-electric text-ink flex items-center gap-1 cursor-pointer"
                    >
                      <ShieldAlert className="w-3 h-3 text-fire shrink-0" />
                      <span className="truncate">Ops ({opsCount})</span>
                    </button>
                    <button
                      onClick={() => {
                        setCategory('community')
                        setScreen('home')
                      }}
                      className="px-2 py-1.5 rounded-md bg-obsidian border border-line hover:border-electric text-ink flex items-center gap-1 cursor-pointer"
                    >
                      <Users className="w-3 h-3 text-agent shrink-0" />
                      <span className="truncate">Comm ({commCount})</span>
                    </button>
                  </div>
                  <div className="flex items-center justify-between text-[10px] text-muted px-0.5">
                    <span>Notifications ({notifications.length})</span>
                    {notifications.length > 0 && (
                      <button onClick={clearHistory} className="text-fire hover:underline cursor-pointer">
                        Clear All
                      </button>
                    )}
                  </div>
                </div>

                {/* Shade Notification Stack */}
                <div className="flex-1 min-h-0 overflow-y-auto p-2.5 space-y-2">
                  {notifications.length === 0 ? (
                    <div className="py-10 text-center text-[11px] text-muted">
                      Notification shade is empty.
                    </div>
                  ) : (
                    notifications.map((n) => {
                      const isUnread = unreadSet.has(n.id)
                      return (
                        <button
                          key={n.id}
                          onClick={() => openNotification(n.id)}
                          className={`w-full text-left rounded-lg bg-panel hover:bg-elevated border border-line border-l-4 ${severityBarColor(
                            n.severity,
                          )} p-2.5 space-y-1 cursor-pointer transition-colors`}
                        >
                          <div className="flex items-center justify-between gap-1 text-[9px] font-mono">
                            <span className="inline-flex items-center gap-1 text-agent">
                              {isUnread && <span className="w-1.5 h-1.5 rounded-full bg-fire" />}
                              {n.category === 'operations' ? 'INTERNAL OPS' : 'COMMUNITY DEMO'} · {n.severity}
                            </span>
                            <span className="text-muted">{formatShortTime(n.timestamp)}</span>
                          </div>
                          <div className="text-[11px] font-medium text-ink leading-snug">{n.title}</div>
                          <div className="text-[10px] text-muted line-clamp-2">{n.body}</div>
                        </button>
                      )
                    })
                  )}
                </div>
              </div>
            )}

            {/* 3. FIRELINE ALERT APP INBOX (HOME) */}
            {screen === 'home' && (
              <div className="flex-1 min-h-0 flex flex-col bg-obsidian">
                {/* App Top Bar */}
                <div className="px-3 py-2 bg-charcoal border-b border-line flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-6 h-6 rounded-md bg-fire/15 border border-fire/45 flex items-center justify-center">
                      <Flame className="w-3.5 h-3.5 text-fire" />
                    </div>
                    <div>
                      <div className="text-xs font-semibold text-ink leading-none">FIRELINE ALERT</div>
                      <div className="text-[9px] font-mono text-muted mt-0.5">
                        {wsOpsConnected || wsCommConnected ? 'WS Connected' : statusLabel} · Nilgiris
                      </div>
                    </div>
                  </div>
                  <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-panel border border-line text-agent">
                    DEMO UI
                  </span>
                </div>

                {/* Two Category Tabs: A. Internal Operations | B. Community Alerts */}
                <div className="grid grid-cols-2 border-b border-line bg-charcoal text-[10px]">
                  {(
                    [
                      ['operations', `INTERNAL OPS (${opsCount})`],
                      ['community', `COMMUNITY (${commCount})`],
                    ] as Array<[PhoneCategory, string]>
                  ).map(([id, label]) => (
                    <button
                      key={id}
                      onClick={() => setCategory(id)}
                      className={`py-2 font-mono font-medium border-b-2 transition-colors cursor-pointer ${
                        category === id
                          ? 'border-electric text-ink bg-obsidian'
                          : 'border-transparent text-muted hover:text-ink'
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                {category === 'community' && (
                  <div className="px-3 py-1.5 bg-fire/10 border-b border-fire/35 text-[9px] text-fire flex items-center gap-1.5">
                    <AlertTriangle className="w-3 h-3 shrink-0" />
                    <span>Community alerts remain DEMO advisories unless authorised.</span>
                  </div>
                )}

                {/* Feed List */}
                <div className="flex-1 min-h-0 overflow-y-auto p-2.5 space-y-2">
                  {filteredFeed.length === 0 ? (
                    <div className="rounded-lg bg-charcoal border border-line p-4 text-center space-y-1.5 mt-4">
                      <Bell className="w-4 h-4 text-muted mx-auto" />
                      <div className="text-[11px] font-medium text-ink">
                        No {category === 'operations' ? 'Operations' : 'Community'} Alerts
                      </div>
                      <p className="text-[10px] text-muted leading-snug">
                        Use the Judge Demonstration Controls to trigger a simulated fire or test notification.
                      </p>
                    </div>
                  ) : (
                    filteredFeed.map((n) => {
                      const isUnread = unreadSet.has(n.id)
                      return (
                        <button
                          key={n.id}
                          onClick={() => openNotification(n.id)}
                          className={`w-full text-left rounded-lg bg-charcoal hover:bg-panel border border-line border-l-4 ${severityBarColor(
                            n.severity,
                          )} p-2.5 space-y-1 cursor-pointer transition-colors`}
                        >
                          <div className="flex items-center justify-between gap-1">
                            <span
                              className={`px-1.5 py-0.2 rounded border text-[9px] font-mono ${severityPillStyle(
                                n.severity,
                              )}`}
                            >
                              {n.severity}
                            </span>
                            <div className="flex items-center gap-1.5 text-[9px] font-mono text-muted">
                              {n.acknowledged && <CheckCircle2 className="w-2.5 h-2.5 text-agent" />}
                              {isUnread && <span className="w-1.5 h-1.5 rounded-full bg-fire" />}
                              <span>{formatShortTime(n.timestamp)}</span>
                            </div>
                          </div>
                          <div className="text-[11px] font-medium text-ink leading-snug">{n.title}</div>
                          <p className="text-[10px] text-muted leading-snug line-clamp-2">{n.body}</p>
                          <div className="flex items-center justify-between text-[9px] font-mono text-muted pt-0.5">
                            <span className="truncate">{n.locationName}</span>
                            <span className="shrink-0">{n.incidentId}</span>
                          </div>
                        </button>
                      )
                    })
                  )}
                </div>
              </div>
            )}

            {/* 4. INCIDENT DETAIL SCREEN */}
            {screen === 'detail' && (
              <div className="flex-1 min-h-0 flex flex-col bg-obsidian">
                <div className="px-3 py-2 bg-charcoal border-b border-line flex items-center justify-between">
                  <button
                    onClick={() => setScreen('home')}
                    className="inline-flex items-center gap-1 text-[11px] text-agent hover:text-ink cursor-pointer"
                  >
                    <ArrowLeft className="w-3.5 h-3.5" />
                    <span>Inbox</span>
                  </button>
                  <span className="text-[10px] font-mono text-muted">INCIDENT DETAIL</span>
                </div>

                {selectedNotification ? (
                  <div className="flex-1 min-h-0 overflow-y-auto p-3 space-y-2.5 text-[11px]">
                    <div className="flex items-center justify-between gap-1.5">
                      <span
                        className={`px-2 py-0.5 rounded border text-[10px] font-mono font-medium ${severityPillStyle(
                          selectedNotification.severity,
                        )}`}
                      >
                        {selectedNotification.severity} · {selectedNotification.eventType}
                      </span>
                      <span className="text-[9px] font-mono px-1.5 py-0.5 rounded bg-charcoal border border-line text-fire">
                        DEMO / SIM
                      </span>
                    </div>

                    <div className="space-y-1">
                      <div className="text-xs font-semibold text-ink leading-snug">
                        {selectedNotification.title}
                      </div>
                      {selectedNotification.titleTa && (
                        <div className="text-[10px] text-muted">{selectedNotification.titleTa}</div>
                      )}
                    </div>

                    <div className="rounded-md bg-charcoal border border-line p-2.5 space-y-1.5 text-[10px]">
                      <div className="flex justify-between font-mono">
                        <span className="text-muted">Incident ID</span>
                        <span className="text-ink">{selectedNotification.incidentId}</span>
                      </div>
                      <div className="flex justify-between font-mono">
                        <span className="text-muted">Coordinates</span>
                        <span className="text-agent">
                          {selectedNotification.latitude.toFixed(4)}°N, {selectedNotification.longitude.toFixed(4)}°E
                        </span>
                      </div>
                      <div className="flex justify-between">
                        <span className="text-muted">Location</span>
                        <span className="text-ink text-right">{selectedNotification.locationName}</span>
                      </div>
                      <div className="flex justify-between font-mono">
                        <span className="text-muted">Channel</span>
                        <span className="text-ink uppercase">
                          {selectedNotification.category === 'operations'
                            ? 'System A · Operations'
                            : 'System B · Community Demo'}
                        </span>
                      </div>
                      <div className="flex justify-between font-mono">
                        <span className="text-muted">Delivery</span>
                        <span className="text-agent">{selectedNotification.deliveredVia}</span>
                      </div>
                    </div>

                    <div className="rounded-md bg-panel border border-line p-2.5 space-y-1.5">
                      <div className="text-[10px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1">
                        <MapPin className="w-3 h-3 text-fire" /> Message Payload
                      </div>
                      <p className="text-[11px] text-ink leading-relaxed">{selectedNotification.body}</p>
                      {selectedNotification.bodyTa && (
                        <p className="text-[10px] text-muted leading-relaxed pt-1 border-t border-line">
                          {selectedNotification.bodyTa}
                        </p>
                      )}
                      {selectedNotification.affectedAreaText && (
                        <div className="text-[10px] font-mono text-fire pt-1">
                          {selectedNotification.affectedAreaText}
                        </div>
                      )}
                    </div>

                    {selectedNotification.category === 'operations' ? (
                      selectedNotification.acknowledged ? (
                        <div className="rounded-md bg-electric/15 border border-electric/45 p-2 text-center text-[10px] text-agent font-mono">
                          ACKNOWLEDGED BY {selectedNotification.acknowledgedBy || 'OPERATOR'}
                        </div>
                      ) : (
                        <button
                          onClick={() => void acknowledgeNotification(selectedNotification.id)}
                          className="w-full py-2 rounded-md bg-electric hover:bg-[#4386C9] text-[#F2F4F5] text-xs font-medium inline-flex items-center justify-center gap-1.5 cursor-pointer"
                        >
                          <CheckCircle2 className="w-3.5 h-3.5" />
                          Acknowledge Alert
                        </button>
                      )
                    ) : (
                      <div className="rounded-md bg-fire/12 border border-fire/40 p-2 text-[10px] text-fire leading-snug">
                        Community Demo Advisory — Public distribution requires authorised duty officer sign-off.
                      </div>
                    )}
                  </div>
                ) : (
                  <div className="flex-1 flex items-center justify-center p-4 text-center text-xs text-muted">
                    Select a notification from the inbox or notification drawer to view incident details.
                  </div>
                )}
              </div>
            )}
          </div>

          {/* Bottom Android Navigation Bar */}
          <div className="shrink-0 h-9 px-6 bg-charcoal border-t border-line flex items-center justify-between text-muted">
            <button
              onClick={handleBack}
              aria-label="Android Back"
              title="Back"
              className="p-1.5 rounded hover:text-ink cursor-pointer"
            >
              <ChevronLeft className="w-4 h-4" />
            </button>
            <button
              onClick={() => setScreen('home')}
              aria-label="Android Home"
              title="App Home"
              className={`p-1.5 rounded cursor-pointer ${screen === 'home' ? 'text-electric' : 'hover:text-ink'}`}
            >
              <Home className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setScreen('drawer')}
              aria-label="Android Notification Drawer"
              title="Notification Drawer"
              className={`p-1.5 rounded cursor-pointer ${screen === 'drawer' ? 'text-electric' : 'hover:text-ink'}`}
            >
              <Square className="w-3.5 h-3.5" />
            </button>
            <button
              onClick={() => setScreen('lock' as PhoneScreen)}
              aria-label="Android Lock Screen"
              title="Lock Screen"
              className={`p-1.5 rounded cursor-pointer ${screen === 'lock' ? 'text-electric' : 'hover:text-ink'}`}
            >
              <Lock className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
