import { useEffect, useMemo, useState } from 'react'
import { ChevronDown, ChevronRight, Eye, EyeOff, Layers, RotateCcw, Search } from 'lucide-react'
import {
  CATEGORY_LABELS,
  LAYER_REGISTRY,
  type LayerCategory,
  type LayerId,
  type LayerStateMap,
} from '../layers/layerRegistry'
import type { DistrictOverviewData } from '../types'

export interface SearchHit {
  label: string
  sub: string
  xKm: number
  zKm: number
  lat: number
  lon: number
  kind: 'place' | 'accommodation'
  phone?: string | null
  website?: string | null
  accomKind?: string
}

interface LayerControlPanelProps {
  layerState: LayerStateMap
  overview: DistrictOverviewData | null
  localLoading?: boolean
  onToggleLayer: (id: LayerId) => void
  onToggleCategory: (cat: LayerCategory, visible: boolean) => void
  onChangeOpacity: (id: LayerId, opacity: number) => void
  onShowAll: () => void
  onHideOptional: () => void
  onResetLayers: () => void
  onSelectSearchHit?: (hit: SearchHit) => void
}

const CATEGORIES: LayerCategory[] = [
  'terrain',
  'environmental',
  'infrastructure',
  'accommodation',
  'fireline',
]

export function LayerControlPanel({
  layerState,
  overview,
  localLoading,
  onToggleLayer,
  onToggleCategory,
  onChangeOpacity,
  onShowAll,
  onHideOptional,
  onResetLayers,
  onSelectSearchHit,
}: LayerControlPanelProps) {
  const [openCats, setOpenCats] = useState<Record<LayerCategory, boolean>>({
    terrain: true,
    environmental: true,
    infrastructure: false,
    accommodation: true,
    fireline: true,
  })
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')

  useEffect(() => {
    const id = window.setTimeout(() => setDebouncedQuery(query), 150)
    return () => window.clearTimeout(id)
  }, [query])

  const searchResults = useMemo<SearchHit[]>(() => {
    const q = debouncedQuery.trim().toLowerCase()
    if (!q || !overview) return []
    const hits: SearchHit[] = []
    for (const p of overview.places) {
      if (p.name.toLowerCase().includes(q)) {
        hits.push({
          label: p.name,
          sub: p.kind,
          xKm: p.x_km,
          zKm: p.z_km,
          lat: p.lat,
          lon: p.lon,
          kind: 'place',
        })
      }
      if (hits.length >= 8) break
    }
    for (const a of overview.accommodations) {
      if (hits.length >= 12) break
      if (a.name.toLowerCase().includes(q) || a.kind.toLowerCase().includes(q)) {
        hits.push({
          label: a.name,
          sub: `Accommodation (${a.kind})`,
          xKm: a.x_km,
          zKm: a.z_km,
          lat: a.lat,
          lon: a.lon,
          kind: 'accommodation',
          phone: a.phone,
          website: a.website,
          accomKind: a.kind,
        })
      }
    }
    return hits
  }, [debouncedQuery, overview])

  return (
    <div className="bg-panel border border-line rounded-lg p-3 space-y-2.5">
      <div className="flex items-center justify-between gap-2">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
          <Layers className="w-3.5 h-3.5 text-sky-400" />
          Interactive Layers
        </span>
        {localLoading && (
          <span className="text-[10px] text-amber-300 animate-pulse">Loading local...</span>
        )}
      </div>

      {/* Feature search */}
      {overview && onSelectSearchHit && (
        <div className="relative">
          <div className="flex items-center bg-charcoal border border-line rounded px-2 py-1 gap-1.5">
            <Search className="w-3.5 h-3.5 text-muted shrink-0" />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search town, peak, hotel..."
              className="w-full bg-transparent text-xs text-ink placeholder:text-muted focus:outline-none"
            />
          </div>
          {searchResults.length > 0 && (
            <div className="mt-1 max-h-36 overflow-y-auto bg-obsidian border border-line rounded divide-y divide-line/60 text-[11px]">
              {searchResults.map((h, i) => (
                <button
                  key={`${h.label}-${i}`}
                  onClick={() => {
                    onSelectSearchHit(h)
                    setQuery('')
                  }}
                  className="w-full px-2 py-1.5 text-left hover:bg-panel flex items-center justify-between gap-2 cursor-pointer"
                >
                  <span className="text-ink truncate">{h.label}</span>
                  <span className="text-[10px] text-muted shrink-0 capitalize">{h.sub}</span>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Bulk actions */}
      <div className="grid grid-cols-3 gap-1 text-[10px]">
        <button
          onClick={onShowAll}
          className="inline-flex items-center justify-center gap-1 py-1 rounded bg-charcoal hover:bg-line border border-line text-ink cursor-pointer"
        >
          <Eye className="w-3 h-3 text-emerald-400" /> Show All
        </button>
        <button
          onClick={onHideOptional}
          className="inline-flex items-center justify-center gap-1 py-1 rounded bg-charcoal hover:bg-line border border-line text-muted hover:text-ink cursor-pointer"
        >
          <EyeOff className="w-3 h-3" /> Minimal
        </button>
        <button
          onClick={onResetLayers}
          className="inline-flex items-center justify-center gap-1 py-1 rounded bg-charcoal hover:bg-line border border-line text-muted hover:text-ink cursor-pointer"
        >
          <RotateCcw className="w-3 h-3" /> Reset
        </button>
      </div>

      {/* Category Accordions */}
      <div className="space-y-1.5">
        {CATEGORIES.map((cat) => {
          const items = LAYER_REGISTRY.filter((l) => l.category === cat)
          const avail = items.filter((l) => l.available)
          const activeCount = avail.filter((l) => layerState[l.id]?.visible).length
          const isOpen = openCats[cat]

          return (
            <div key={cat} className="bg-charcoal border border-line/80 rounded overflow-hidden">
              <div className="flex items-center justify-between px-2 py-1.5 bg-obsidian/50">
                <button
                  onClick={() => setOpenCats((p) => ({ ...p, [cat]: !p[cat] }))}
                  className="flex items-center gap-1 text-[11px] font-medium text-ink cursor-pointer text-left flex-1"
                >
                  {isOpen ? <ChevronDown className="w-3 h-3 text-muted" /> : <ChevronRight className="w-3 h-3 text-muted" />}
                  <span>{CATEGORY_LABELS[cat]}</span>
                  <span className="text-[10px] text-muted tabular-nums">({activeCount}/{avail.length})</span>
                </button>
                <div className="flex items-center gap-1 text-[9px]">
                  <button
                    onClick={() => onToggleCategory(cat, true)}
                    className="px-1 py-0.5 rounded text-emerald-300 hover:bg-emerald-500/15 cursor-pointer"
                  >
                    All
                  </button>
                  <button
                    onClick={() => onToggleCategory(cat, false)}
                    className="px-1 py-0.5 rounded text-muted hover:bg-line cursor-pointer"
                  >
                    None
                  </button>
                </div>
              </div>

              {isOpen && (
                <div className="p-1.5 space-y-1">
                  {items.map((def) => {
                    const st = layerState[def.id]
                    return (
                      <div key={def.id} className="text-[11px]">
                        <button
                          disabled={!def.available}
                          onClick={() => onToggleLayer(def.id)}
                          title={def.available ? `Source: ${def.dataSource}` : def.unavailableReason}
                          className={`w-full flex items-center justify-between gap-2 px-1.5 py-1 rounded text-left transition-colors ${
                            !def.available
                              ? 'opacity-45 cursor-not-allowed text-muted'
                              : st?.visible
                                ? 'bg-panel text-ink cursor-pointer'
                                : 'text-muted hover:text-ink hover:bg-panel/50 cursor-pointer'
                          }`}
                        >
                          <span className="truncate">{def.name}</span>
                          {def.available ? (
                            <span
                              className={`text-[9px] font-semibold px-1.5 py-0.2 rounded shrink-0 ${
                                st?.visible
                                  ? 'bg-emerald-500/20 text-emerald-300'
                                  : 'bg-obsidian text-muted'
                              }`}
                            >
                              {st?.visible ? 'ON' : 'OFF'}
                            </span>
                          ) : (
                            <span className="text-[9px] px-1 rounded bg-amber-500/10 text-amber-300/80 shrink-0">
                              N/A
                            </span>
                          )}
                        </button>
                        {def.available && def.supportsOpacity && st?.visible && (
                          <div className="flex items-center gap-2 px-2 pb-1 pt-0.5 text-[10px] text-muted tabular-nums">
                            <span>Opacity</span>
                            <input
                              type="range"
                              min={0.15}
                              max={1}
                              step={0.05}
                              value={st.opacity}
                              onChange={(e) => onChangeOpacity(def.id, Number(e.target.value))}
                              className="flex-1 accent-purple-500 h-1"
                            />
                            <span>{Math.round(st.opacity * 100)}%</span>
                          </div>
                        )}
                      </div>
                    )
                  })}
                </div>
              )}
            </div>
          )
        })}
      </div>
    </div>
  )
}
