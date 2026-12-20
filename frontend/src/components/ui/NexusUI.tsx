import type { ButtonHTMLAttributes, ReactNode } from 'react'

export function NexusCard({
  children,
  className = '',
  elevated = false,
}: {
  children: ReactNode
  className?: string
  elevated?: boolean
}) {
  return (
    <div
      className={`${
        elevated ? 'bg-elevated' : 'bg-panel'
      } border border-line rounded-lg shadow-xs ${className}`}
    >
      {children}
    </div>
  )
}

export type BadgeTone = 'blue' | 'cyan' | 'orange' | 'amber' | 'red' | 'violet' | 'neutral'

const TONE_MAP: Record<BadgeTone, string> = {
  blue: 'bg-electric/15 border-electric/45 text-agent',
  cyan: 'bg-charcoal border-agent/30 text-agent',
  orange: 'bg-fire/15 border-fire/45 text-fire',
  amber: 'bg-fire/12 border-fire/40 text-fire',
  red: 'bg-critical/15 border-critical/45 text-critical',
  violet: 'bg-risk/15 border-risk/40 text-[#C5BCF2]',
  neutral: 'bg-charcoal border-line text-muted',
}

export function NexusBadge({
  children,
  tone = 'neutral',
  className = '',
}: {
  children: ReactNode
  tone?: BadgeTone
  className?: string
}) {
  return (
    <span
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[11px] font-medium ${TONE_MAP[tone]} ${className}`}
    >
      {children}
    </span>
  )
}

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'

const BTN_VARIANTS: Record<ButtonVariant, string> = {
  primary: 'bg-electric hover:bg-[#4386C9] border border-electric text-[#F2F4F5] font-medium',
  secondary: 'bg-charcoal hover:bg-elevated border border-line text-ink font-medium',
  ghost: 'bg-transparent hover:bg-panel border border-transparent text-muted hover:text-ink',
  danger: 'bg-critical hover:bg-[#E06868] border border-critical text-[#F2F4F5] font-medium',
}

export function NexusButton({
  variant = 'secondary',
  className = '',
  children,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & {
  variant?: ButtonVariant
}) {
  return (
    <button
      {...props}
      className={`inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md text-xs transition-colors duration-150 cursor-pointer disabled:opacity-45 disabled:pointer-events-none ${BTN_VARIANTS[variant]} ${className}`}
    >
      {children}
    </button>
  )
}

export function NexusPageHeader({
  title,
  description,
  icon,
  badges,
  actions,
}: {
  title: string
  description: string
  icon?: ReactNode
  badges?: ReactNode
  actions?: ReactNode
}) {
  return (
    <header className="border-b border-line pb-3.5 flex flex-wrap items-end justify-between gap-4">
      <div className="space-y-1 min-w-0">
        {badges && <div className="flex flex-wrap items-center gap-1.5">{badges}</div>}
        <h2 className="text-base font-semibold text-ink flex items-center gap-2 tracking-tight">
          {icon}
          <span>{title}</span>
        </h2>
        <p className="text-xs text-muted max-w-3xl leading-relaxed">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
    </header>
  )
}

export function NexusMetricStrip({
  items,
  className = '',
}: {
  items: Array<{ label: string; value: string; sub?: string; toneClass?: string }>
  className?: string
}) {
  return (
    <div
      className={`bg-charcoal border border-line rounded-lg grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 divide-y sm:divide-y-0 sm:divide-x divide-line tabular-nums ${className}`}
    >
      {items.map((item) => (
        <div key={item.label} className="px-3.5 py-2.5 min-w-0">
          <div className="text-[11px] text-muted truncate">{item.label}</div>
          <div className={`text-sm font-mono font-semibold mt-0.5 truncate ${item.toneClass ?? 'text-ink'}`}>
            {item.value}
          </div>
          {item.sub && <div className="text-[10px] text-muted truncate mt-0.5">{item.sub}</div>}
        </div>
      ))}
    </div>
  )
}

export function NexusEmptyState({
  title,
  description,
  action,
}: {
  title: string
  description: string
  action?: ReactNode
}) {
  return (
    <div className="border border-dashed border-line rounded-lg bg-charcoal px-6 py-9 text-center space-y-2">
      <div className="text-sm font-medium text-ink">{title}</div>
      <p className="text-xs text-muted max-w-md mx-auto leading-relaxed">{description}</p>
      {action && <div className="pt-2">{action}</div>}
    </div>
  )
}

export function NexusConfirmModal({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  onConfirm,
  onCancel,
}: {
  open: boolean
  title: string
  description: string
  confirmLabel?: string
  onConfirm: () => void
  onCancel: () => void
}) {
  if (!open) return null
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="nexus-confirm-title"
      className="fixed inset-0 z-50 bg-black/70 flex items-center justify-center p-4"
    >
      <div className="w-full max-w-sm bg-elevated border border-line rounded-lg shadow-xl p-4 space-y-3">
        <h3 id="nexus-confirm-title" className="text-sm font-semibold text-ink">
          {title}
        </h3>
        <p className="text-xs text-muted leading-relaxed">{description}</p>
        <div className="flex items-center justify-end gap-2 pt-1">
          <button
            onClick={onCancel}
            className="px-3 py-1.5 rounded-md bg-charcoal border border-line text-xs text-ink hover:bg-panel cursor-pointer"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="px-3 py-1.5 rounded-md bg-critical text-[#F2F4F5] text-xs font-medium hover:bg-[#E06868] cursor-pointer"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
