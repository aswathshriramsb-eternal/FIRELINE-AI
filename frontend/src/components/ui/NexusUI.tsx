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
      } border border-line rounded-lg transition-colors duration-150 ${className}`}
    >
      {children}
    </div>
  )
}

export type BadgeTone = 'blue' | 'cyan' | 'orange' | 'amber' | 'violet' | 'neutral'

const TONE_MAP: Record<BadgeTone, string> = {
  blue: 'bg-electric/15 border-electric/45 text-blue-200',
  cyan: 'bg-agent/15 border-agent/45 text-agent',
  orange: 'bg-fire/15 border-fire/45 text-fire',
  amber: 'bg-depot/15 border-depot/45 text-depot',
  violet: 'bg-risk/15 border-risk/45 text-risk',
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
      className={`inline-flex items-center gap-1 px-2 py-0.5 rounded border text-[10px] font-medium ${TONE_MAP[tone]} ${className}`}
    >
      {children}
    </span>
  )
}

export type ButtonVariant = 'primary' | 'secondary' | 'ghost' | 'danger'

const BTN_VARIANTS: Record<ButtonVariant, string> = {
  primary: 'bg-electric hover:bg-blue-500 border border-electric text-white font-semibold',
  secondary: 'bg-charcoal hover:bg-elevated border border-line text-ink font-medium',
  ghost: 'bg-transparent hover:bg-panel border border-transparent text-muted hover:text-ink',
  danger: 'bg-fire hover:bg-orange-400 border border-fire text-[#120902] font-semibold',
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
      className={`inline-flex items-center justify-center gap-1.5 px-3 py-1.5 rounded-md text-xs transition-all duration-150 hover:-translate-y-px active:translate-y-px active:scale-[0.985] cursor-pointer disabled:opacity-45 disabled:pointer-events-none ${BTN_VARIANTS[variant]} ${className}`}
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
    <div className="bg-panel border border-line rounded-lg px-4 py-3.5 flex flex-wrap items-center justify-between gap-3">
      <div className="space-y-1 min-w-0">
        {badges && <div className="flex flex-wrap items-center gap-1.5">{badges}</div>}
        <h2 className="text-base font-semibold text-ink flex items-center gap-2 tracking-tight">
          {icon}
          <span>{title}</span>
        </h2>
        <p className="text-xs text-muted max-w-3xl leading-relaxed">{description}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>}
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
      className="fixed inset-0 z-50 bg-black/65 backdrop-blur-[2px] flex items-center justify-center p-4"
    >
      <div className="w-full max-w-sm bg-elevated border border-line rounded-lg shadow-2xl p-4 space-y-3">
        <h3 id="nexus-confirm-title" className="text-sm font-semibold text-ink">
          {title}
        </h3>
        <p className="text-xs text-muted leading-relaxed">{description}</p>
        <div className="flex items-center justify-end gap-2 pt-1">
          <button
            onClick={onCancel}
            className="px-3 py-1.5 rounded bg-charcoal border border-line text-xs text-ink hover:border-agent/50 cursor-pointer"
          >
            Cancel
          </button>
          <button
            onClick={onConfirm}
            className="px-3 py-1.5 rounded bg-fire text-[#120902] text-xs font-semibold hover:bg-orange-400 cursor-pointer"
          >
            {confirmLabel}
          </button>
        </div>
      </div>
    </div>
  )
}
