import {
  AlertTriangle,
  Bell,
  Eye,
  Flame,
  Info,
  Layers,
  RotateCcw,
  Send,
  ShieldAlert,
  Smartphone,
  Trash2,
  Users,
} from 'lucide-react'
import { useVirtualPhone, type PhoneScreen } from '../context/VirtualPhoneContext'
import { VirtualSmartphone } from './VirtualSmartphone'
import { NexusBadge, NexusButton, NexusCard, NexusMetricStrip, NexusPageHeader } from './ui/NexusUI'

const OPS_TAXONOMY = [
  ['FIRE_DETECTED', 'Fire detected across 64×64 grid'],
  ['INTENSITY_INCREASED', 'Fire intensity increased / rapid expansion'],
  ['SPREAD_UPDATED', 'Fire spread prediction updated'],
  ['TEAM_ASSIGNED', 'Firefighting team assigned by Model 05'],
  ['RESOURCE_SHORTAGE', 'Unit suppressant depleted / depot refill'],
  ['INCIDENT_CONTAINED', 'Active perimeter suppressed / contained'],
] as const

const COMM_TAXONOMY = [
  ['NEARBY_FIRE', 'Nearby fire detected'],
  ['AFFECTED_AREA', 'Potentially affected area boundary'],
  ['EVACUATION_ADVISORY', 'Evacuation advisory demonstration'],
  ['SAFETY_INFO', 'Safety information & road clearance'],
] as const

export function FirelineAlertWorkspace({
  onOpenSimulationTwin,
  onOpenIncidents,
}: {
  onOpenSimulationTwin: () => void
  onOpenIncidents: () => void
}) {
  const {
    screen,
    category,
    notifications,
    unreadCount,
    linkStatus,
    wsOpsConnected,
    wsCommConnected,
    busy,
    lastError,
    lastBanner,
    setScreen,
    setCategory,
    openLatestNotification,
    viewIncidentDetails,
    triggerSimulatedFire,
    sendTestNotification,
    clearHistory,
    resetDemo,
    dismissBanner,
  } = useVirtualPhone()

  const opsCount = notifications.filter((n) => n.category === 'operations').length
  const commCount = notifications.filter((n) => n.category === 'community').length
  const firedOpsSet = new Set(notifications.filter((n) => n.category === 'operations').map((n) => n.eventType))
  const firedCommSet = new Set(notifications.filter((n) => n.category === 'community').map((n) => n.eventType))

  const linkLabel =
    linkStatus === 'LIVE_WS'
      ? 'WS Connected'
      : linkStatus === 'API_ONLY'
        ? 'REST Connected'
        : linkStatus === 'DEMO_MODE'
          ? 'DEMO MODE'
          : 'DISCONNECTED'

  return (
    <div className="nexus-enter flex-1 min-h-0 overflow-y-auto p-4 lg:p-6 space-y-5 max-w-7xl w-full mx-auto">
      <NexusPageHeader
        title="FIRELINE ALERT — Virtual Smartphone Demonstration"
        description="Website-only interactive Android smartphone connected to FIRELINE AI simulation events and live WebSocket alerts. State persists across page navigation without duplicating notifications."
        icon={<Smartphone className="w-4 h-4 text-electric" />}
        badges={
          <>
            <NexusBadge tone={linkStatus === 'LIVE_WS' ? 'blue' : linkStatus === 'DISCONNECTED' ? 'red' : 'amber'}>
              {linkLabel}
            </NexusBadge>
            <NexusBadge tone="orange">WEBSITE DEMO ONLY · NO APK REQUIRED</NexusBadge>
          </>
        }
        actions={
          <div className="flex flex-wrap items-center gap-2">
            <NexusButton variant="secondary" onClick={onOpenSimulationTwin}>
              <Layers className="w-3.5 h-3.5" />
              Simulation Twin
            </NexusButton>
            <NexusButton variant="secondary" onClick={onOpenIncidents}>
              <ShieldAlert className="w-3.5 h-3.5" />
              Incident Console
            </NexusButton>
          </div>
        }
      />

      <NexusMetricStrip
        items={[
          {
            label: 'Backend Stream',
            value: linkLabel,
            sub: `Ops WS:${wsOpsConnected ? 'ON' : 'OFF'} · Comm WS:${wsCommConnected ? 'ON' : 'OFF'}`,
            toneClass: linkStatus === 'LIVE_WS' ? 'text-agent' : linkStatus === 'DISCONNECTED' ? 'text-critical' : 'text-fire',
          },
          { label: 'Total Stored', value: String(notifications.length), sub: 'Persisted in browser' },
          {
            label: 'Unread Alerts',
            value: String(unreadCount),
            sub: 'Synced with top Bell',
            toneClass: unreadCount > 0 ? 'text-fire' : 'text-ink',
          },
          { label: 'Internal Operations', value: String(opsCount), sub: 'System A feed' },
          { label: 'Community Demo', value: String(commCount), sub: 'System B advisories' },
          { label: 'Active Screen', value: screen.toUpperCase(), sub: `Category: ${category}`, toneClass: 'text-agent' },
        ]}
      />

      {lastBanner && (
        <div className="px-3.5 py-2 rounded-md bg-electric/15 border border-electric/45 text-xs text-agent flex justify-between items-center">
          <span>{lastBanner}</span>
          <button onClick={dismissBanner} className="underline cursor-pointer">
            Dismiss
          </button>
        </div>
      )}

      {lastError && (
        <div className="px-3.5 py-2 rounded-md bg-fire/15 border border-fire/45 text-xs text-fire">
          {lastError}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
        {/* LEFT COLUMN: Realistic Interactive Android Virtual Device */}
        <div className="lg:col-span-5 flex flex-col items-center space-y-3">
          <VirtualSmartphone />

          {/* Quick Device Screen Jump Bar for Judges */}
          <div className="flex flex-wrap items-center justify-center gap-1.5 text-[11px]">
            {(
              [
                ['lock', 'Lock Screen'],
                ['drawer', 'Notification Drawer'],
                ['home', 'App Home'],
                ['detail', 'Incident Details'],
              ] as Array<[PhoneScreen, string]>
            ).map(([id, label]) => (
              <button
                key={id}
                onClick={() => setScreen(id)}
                className={`px-2.5 py-1 rounded-md border transition-colors cursor-pointer ${
                  screen === id
                    ? 'bg-electric border-electric text-ink font-medium'
                    : 'bg-charcoal border-line text-muted hover:text-ink'
                }`}
              >
                {label}
              </button>
            ))}
          </div>
        </div>

        {/* RIGHT COLUMN: Judge Controls + Event Taxonomy + Persistence Notes */}
        <div className="lg:col-span-7 space-y-4">
          <NexusCard className="p-4 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-muted">
                Judge Demonstration Controls
              </h3>
              <span className="text-[10px] font-mono text-fire">[DEMO / SIMULATION]</span>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2">
              <NexusButton
                variant="danger"
                disabled={busy}
                onClick={() => void triggerSimulatedFire()}
                className="justify-start"
              >
                <Flame className="w-3.5 h-3.5" />
                Trigger Simulated Fire
              </NexusButton>
              <NexusButton
                variant="primary"
                disabled={busy}
                onClick={() => void sendTestNotification()}
                className="justify-start"
              >
                <Send className="w-3.5 h-3.5" />
                Send Test Notification
              </NexusButton>
              <NexusButton variant="secondary" onClick={openLatestNotification} className="justify-start">
                <Bell className="w-3.5 h-3.5 text-electric" />
                Open Notification
              </NexusButton>
              <NexusButton variant="secondary" onClick={viewIncidentDetails} className="justify-start">
                <Eye className="w-3.5 h-3.5 text-agent" />
                View Incident Details
              </NexusButton>
              <NexusButton variant="secondary" onClick={clearHistory} className="justify-start">
                <Trash2 className="w-3.5 h-3.5 text-fire" />
                Clear Notification History
              </NexusButton>
              <NexusButton variant="secondary" onClick={resetDemo} className="justify-start">
                <RotateCcw className="w-3.5 h-3.5" />
                Reset Demo
              </NexusButton>
            </div>

            <div className="pt-2 border-t border-line flex flex-wrap items-center justify-between gap-2 text-[11px] text-muted">
              <span>Active Phone Channel Focus:</span>
              <div className="flex items-center gap-1.5">
                <button
                  onClick={() => {
                    setCategory('operations')
                    if (screen === 'lock') setScreen('home')
                  }}
                  className={`px-2.5 py-1 rounded border cursor-pointer ${
                    category === 'operations'
                      ? 'bg-electric border-electric text-ink font-medium'
                      : 'bg-charcoal border-line text-muted hover:text-ink'
                  }`}
                >
                  Internal Operations
                </button>
                <button
                  onClick={() => {
                    setCategory('community')
                    if (screen === 'lock') setScreen('home')
                  }}
                  className={`px-2.5 py-1 rounded border cursor-pointer ${
                    category === 'community'
                      ? 'bg-electric border-electric text-ink font-medium'
                      : 'bg-charcoal border-line text-muted hover:text-ink'
                  }`}
                >
                  Community Alerts (Demo)
                </button>
              </div>
            </div>
          </NexusCard>

          {/* Two Categories Coverage */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <NexusCard className="p-3.5 space-y-2">
              <div className="flex items-center justify-between border-b border-line pb-1.5">
                <span className="text-xs font-semibold text-ink flex items-center gap-1.5">
                  <ShieldAlert className="w-3.5 h-3.5 text-fire" />
                  A. Internal Operations Events
                </span>
                <span className="text-[10px] font-mono text-muted">{opsCount} received</span>
              </div>
              <div className="space-y-1.5 text-[11px]">
                {OPS_TAXONOMY.map(([code, desc]) => {
                  const seen = firedOpsSet.has(code)
                  return (
                    <div
                      key={code}
                      className="flex items-center justify-between gap-2 px-2 py-1 rounded bg-charcoal border border-line"
                    >
                      <span className="text-muted truncate">{desc}</span>
                      <span
                        className={`text-[9px] font-mono px-1.5 py-0.2 rounded shrink-0 ${
                          seen ? 'bg-electric/20 text-agent' : 'bg-obsidian text-muted'
                        }`}
                      >
                        {seen ? 'RECEIVED' : 'READY'}
                      </span>
                    </div>
                  )
                })}
              </div>
            </NexusCard>

            <NexusCard className="p-3.5 space-y-2">
              <div className="flex items-center justify-between border-b border-line pb-1.5">
                <span className="text-xs font-semibold text-ink flex items-center gap-1.5">
                  <Users className="w-3.5 h-3.5 text-agent" />
                  B. Community Alerts (Demo Only)
                </span>
                <span className="text-[10px] font-mono text-muted">{commCount} received</span>
              </div>
              <div className="space-y-1.5 text-[11px]">
                {COMM_TAXONOMY.map(([code, desc]) => {
                  const seen = firedCommSet.has(code)
                  return (
                    <div
                      key={code}
                      className="flex items-center justify-between gap-2 px-2 py-1 rounded bg-charcoal border border-line"
                    >
                      <span className="text-muted truncate">{desc}</span>
                      <span
                        className={`text-[9px] font-mono px-1.5 py-0.2 rounded shrink-0 ${
                          seen ? 'bg-fire/15 text-fire' : 'bg-obsidian text-muted'
                        }`}
                      >
                        {seen ? 'SHOWN' : 'READY'}
                      </span>
                    </div>
                  )
                })}
              </div>
              <div className="p-2 rounded bg-fire/10 border border-fire/35 text-[10px] text-fire flex items-start gap-1.5">
                <AlertTriangle className="w-3.5 h-3.5 shrink-0 mt-0.5" />
                <span>
                  Community warnings are demonstrations only and never trigger automated public broadcasts without duty officer authorisation.
                </span>
              </div>
            </NexusCard>
          </div>

          <NexusCard className="p-3.5 flex items-start gap-2.5 text-xs text-muted">
            <Info className="w-4 h-4 text-electric shrink-0 mt-0.5" />
            <div className="space-y-1">
              <div className="font-medium text-ink">Navigation Persistence Guaranteed</div>
              <p className="text-[11px] leading-relaxed">
                This virtual smartphone state (notifications, unread badges, active screen, category, and selected incident) runs in the root <code className="text-agent">VirtualPhoneProvider</code> and persists in browser storage. Switch freely between <strong>Simulation Twin</strong>, <strong>Nilgiris Twin</strong>, <strong>Analytics</strong>, and <strong>FIRELINE ALERT</strong> without resetting or duplicating notifications.
              </p>
            </div>
          </NexusCard>
        </div>
      </div>
    </div>
  )
}
