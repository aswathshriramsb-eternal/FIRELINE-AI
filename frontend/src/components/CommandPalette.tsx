import { useEffect, useMemo, useState } from 'react'
import { Command, CornerDownLeft, Search, X } from 'lucide-react'

export interface CommandItem {
  id: string
  group: string
  label: string
  hint?: string
  action: () => void
}

export function CommandPalette({
  open,
  onClose,
  items,
}: {
  open: boolean
  onClose: () => void
  items: CommandItem[]
}) {
  const [query, setQuery] = useState('')
  const [selectedIndex, setSelectedIndex] = useState(0)

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return items
    return items.filter(
      (item) =>
        item.label.toLowerCase().includes(q) ||
        item.group.toLowerCase().includes(q) ||
        (item.hint ?? '').toLowerCase().includes(q),
    )
  }, [items, query])

  useEffect(() => {
    if (open) {
      setQuery('')
      setSelectedIndex(0)
    }
  }, [open])

  useEffect(() => {
    if (!open) return
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose()
      } else if (e.key === 'ArrowDown') {
        e.preventDefault()
        setSelectedIndex((i) => (filtered.length ? (i + 1) % filtered.length : 0))
      } else if (e.key === 'ArrowUp') {
        e.preventDefault()
        setSelectedIndex((i) => (filtered.length ? (i - 1 + filtered.length) % filtered.length : 0))
      } else if (e.key === 'Enter' && filtered[selectedIndex]) {
        e.preventDefault()
        filtered[selectedIndex].action()
        onClose()
      }
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [filtered, onClose, open, selectedIndex])

  if (!open) return null

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="Global Command Palette"
      className="fixed inset-0 z-50 bg-black/70 flex items-start justify-center pt-[12vh] p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg bg-elevated border border-line rounded-lg shadow-xl overflow-hidden"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-center gap-2.5 px-3.5 py-2.5 border-b border-line bg-charcoal">
          <Search className="w-4 h-4 text-electric shrink-0" />
          <input
            autoFocus
            value={query}
            onChange={(e) => {
              setQuery(e.target.value)
              setSelectedIndex(0)
            }}
            placeholder="Jump to workspace or execute simulation command..."
            className="flex-1 bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none"
          />
          <button
            onClick={onClose}
            aria-label="Close command palette"
            className="p-1 rounded text-muted hover:text-ink cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <div className="max-h-72 overflow-y-auto py-1.5 divide-y divide-line/40">
          {filtered.length === 0 ? (
            <div className="px-4 py-6 text-center text-xs text-muted">
              No matching commands found.
            </div>
          ) : (
            filtered.map((item, idx) => {
              const active = idx === selectedIndex
              return (
                <button
                  key={item.id}
                  onMouseEnter={() => setSelectedIndex(idx)}
                  onClick={() => {
                    item.action()
                    onClose()
                  }}
                  className={`w-full px-3.5 py-2 flex items-center justify-between text-left text-xs transition-colors cursor-pointer ${
                    active ? 'bg-electric/20 text-ink' : 'text-ink/90 hover:bg-panel/60'
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="text-[10px] uppercase tracking-wider text-muted w-20 shrink-0">
                      {item.group}
                    </span>
                    <span className="font-medium truncate">{item.label}</span>
                  </div>
                  {item.hint && (
                    <span className="text-[10px] text-agent flex items-center gap-1 shrink-0">
                      {item.hint}
                      {active && <CornerDownLeft className="w-3 h-3" />}
                    </span>
                  )}
                </button>
              )
            })
          )}
        </div>

        <div className="px-3.5 py-1.5 bg-charcoal border-t border-line flex items-center justify-between text-[10px] text-muted">
          <span className="inline-flex items-center gap-1">
            <Command className="w-3 h-3 text-electric" /> ↑↓ Navigate · ↵ Execute · Esc Close
          </span>
          <span className="font-mono">FIRELINE AI · GIS COMMAND</span>
        </div>
      </div>
    </div>
  )
}
