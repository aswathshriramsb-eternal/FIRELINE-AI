import { LAYER_REGISTRY, type LayerId, type LayerStateMap } from '../layers/layerRegistry'

interface DynamicLegendProps {
  layerState: LayerStateMap
  allowedIds?: LayerId[]
}

export function DynamicLegend({ layerState, allowedIds }: DynamicLegendProps) {
  const activeLegends = LAYER_REGISTRY.filter((def) => {
    if (!def.available || !def.legend) return false
    if (allowedIds && !allowedIds.includes(def.id)) return false
    return Boolean(layerState[def.id]?.visible)
  })

  if (activeLegends.length === 0) return null

  return (
    <div className="pointer-events-none max-w-[235px] max-h-[250px] overflow-y-auto bg-[#0e1114]/88 border border-line/90 rounded-lg p-2.5 space-y-2 text-[10px] backdrop-blur-xs">
      <div className="text-[10px] font-semibold uppercase tracking-wider text-muted border-b border-line/70 pb-1">
        Active Layer Legend ({activeLegends.length})
      </div>
      {activeLegends.map((def) => {
        const leg = def.legend!
        return (
          <div key={def.id} className="space-y-1">
            <div className="font-medium text-ink">{leg.title}</div>
            {leg.type === 'continuous' && leg.gradientCss ? (
              <div>
                <div
                  className="h-2 rounded-sm border border-white/10"
                  style={{ background: leg.gradientCss }}
                />
                <div className="flex justify-between text-[9px] text-muted mt-0.5 tabular-nums">
                  <span>{leg.minLabel}</span>
                  <span>{leg.maxLabel}</span>
                </div>
              </div>
            ) : (
              <div className="space-y-0.5">
                {(leg.swatches ?? []).map((sw) => (
                  <div key={sw.label} className="flex items-center gap-1.5 text-muted">
                    <span
                      className="w-2.5 h-2.5 rounded-xs shrink-0 border border-white/15"
                      style={{ backgroundColor: sw.color }}
                    />
                    <span className="truncate">{sw.label}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
