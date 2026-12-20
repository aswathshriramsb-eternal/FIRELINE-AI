import { Check, Compass, Crosshair, RotateCcw, X } from 'lucide-react'
import type { LayerCategory, LayerId, LayerStateMap } from '../layers/layerRegistry'
import type { DistrictOverviewData, ZoomScaleLevel } from '../types'
import { CellInspector, type InspectedEntity } from './CellInspector'
import { LayerControlPanel, type SearchHit } from './LayerControlPanel'
import type { SelectedAreaInfo } from './twin3d/DistrictExplorer3D'

interface GeographicControlsProps {
  zoomScale: ZoomScaleLevel
  camDistKm: number
  overview: DistrictOverviewData | null
  layerState: LayerStateMap
  localLoading: boolean
  selectAreaMode: boolean
  selectedArea: SelectedAreaInfo | null
  confirmingArea: boolean
  inspectedEntity: InspectedEntity | null
  onNavigateScale: (preset: ZoomScaleLevel | 'reset') => void
  onNavigateToCoords: (xKm: number, zKm: number) => void
  onToggleLayer: (id: LayerId) => void
  onToggleCategory: (cat: LayerCategory, visible: boolean) => void
  onChangeOpacity: (id: LayerId, opacity: number) => void
  onShowAllLayers: () => void
  onHideOptionalLayers: () => void
  onResetLayers: () => void
  onSelectSearchHit: (hit: SearchHit) => void
  onToggleSelectArea: () => void
  onConfirmArea: () => void
  onCancelArea: () => void
  onClearInspected: () => void
}

export function GeographicControls({
  zoomScale,
  camDistKm,
  overview,
  layerState,
  localLoading,
  selectAreaMode,
  selectedArea,
  confirmingArea,
  inspectedEntity,
  onNavigateScale,
  onNavigateToCoords,
  onToggleLayer,
  onToggleCategory,
  onChangeOpacity,
  onShowAllLayers,
  onHideOptionalLayers,
  onResetLayers,
  onSelectSearchHit,
  onToggleSelectArea,
  onConfirmArea,
  onCancelArea,
  onClearInspected,
}: GeographicControlsProps) {
  return (
    <aside className="w-full lg:w-[336px] shrink-0 bg-charcoal border-t lg:border-t-0 lg:border-l border-line overflow-y-auto p-3 space-y-3">
      {/* Multi-Scale Camera Navigation */}
      <div className="bg-panel border border-line rounded-lg p-3 space-y-2">
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
            <Compass className="w-3.5 h-3.5 text-electric" />
            Geographical Navigation
          </span>
          <span className="text-[10px] px-1.5 py-0.5 rounded bg-electric/15 border border-electric/35 text-agent font-mono font-medium uppercase tabular-nums">
            {zoomScale} ({camDistKm.toFixed(1)} km)
          </span>
        </div>

        <div className="grid grid-cols-3 gap-1.5 text-[11px]">
          {(
            [
              ['district', 'District'],
              ['regional', 'Regional'],
              ['local', 'Local'],
            ] as const
          ).map(([id, label]) => (
            <button
              key={id}
              onClick={() => onNavigateScale(id)}
              className={`py-1.5 rounded border text-center cursor-pointer transition-colors ${
                zoomScale === id
                  ? 'bg-electric border-electric text-[#F2F4F5] font-medium'
                  : 'bg-charcoal border-line text-muted hover:text-ink'
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <button
          onClick={() => onNavigateScale('reset')}
          className="w-full inline-flex items-center justify-center gap-1.5 py-1.5 rounded bg-charcoal hover:bg-line border border-line text-xs text-ink cursor-pointer"
        >
          <RotateCcw className="w-3.5 h-3.5" /> Reset Camera (District Overview)
        </button>
      </div>

      {/* Select Simulation Area (6.4 km x 6.4 km -> 64x64) */}
      <div
        className={`rounded-lg p-3 space-y-2 border ${
          selectAreaMode
            ? 'bg-charcoal border-fire'
            : 'bg-panel border-line'
        }`}
      >
        <div className="flex items-center justify-between">
          <span className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
            <Crosshair className="w-3.5 h-3.5 text-fire" />
            Simulation Area (64×64)
          </span>
          <span className="text-[10px] text-muted">6.4 × 6.4 km</span>
        </div>

        <button
          onClick={onToggleSelectArea}
          className={`w-full inline-flex items-center justify-center gap-1.5 py-2 rounded-md font-medium text-xs cursor-pointer transition-colors ${
            selectAreaMode
              ? 'bg-fire text-[#140902]'
              : 'bg-electric hover:bg-[#4386C9] text-[#F2F4F5]'
          }`}
        >
          <Crosshair className="w-3.5 h-3.5" />
          {selectAreaMode ? 'Click Terrain to Place 6.4 km Box' : 'Select Simulation Area'}
        </button>

        {selectedArea && (
          <div className="bg-charcoal border border-line rounded p-2.5 space-y-1.5 text-[11px] tabular-nums">
            <div className="flex justify-between">
              <span className="text-muted">Center</span>
              <span className="text-agent font-mono font-medium">
                {selectedArea.centerLat.toFixed(4)}°N, {selectedArea.centerLon.toFixed(4)}°E
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Dimensions</span>
              <span className="text-ink">6.4 km × 6.4 km (100 m/cell)</span>
            </div>
            <div className="flex justify-between">
              <span className="text-muted">Center Elev</span>
              <span className="text-ink">{selectedArea.elevM} m</span>
            </div>
            <div className="grid grid-cols-2 gap-1.5 pt-1">
              <button
                onClick={onConfirmArea}
                disabled={confirmingArea}
                className="inline-flex items-center justify-center gap-1 py-1.5 rounded-md bg-electric hover:bg-[#4386C9] text-[#F2F4F5] font-medium cursor-pointer disabled:opacity-50"
              >
                <Check className="w-3.5 h-3.5" />
                {confirmingArea ? 'Loading...' : 'Confirm & Sim'}
              </button>
              <button
                onClick={onCancelArea}
                className="inline-flex items-center justify-center gap-1 py-1.5 rounded bg-panel hover:bg-line border border-line text-muted hover:text-ink cursor-pointer"
              >
                <X className="w-3.5 h-3.5" /> Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Unified Geographical Feature Inspector */}
      <CellInspector
        entity={inspectedEntity}
        onClear={onClearInspected}
        onNavigateTo={onNavigateToCoords}
      />

      {/* Centralized 5-Category Layer Control Panel + Search */}
      <LayerControlPanel
        layerState={layerState}
        overview={overview}
        localLoading={localLoading}
        onToggleLayer={onToggleLayer}
        onToggleCategory={onToggleCategory}
        onChangeOpacity={onChangeOpacity}
        onShowAll={onShowAllLayers}
        onHideOptional={onHideOptionalLayers}
        onResetLayers={onResetLayers}
        onSelectSearchHit={onSelectSearchHit}
      />
    </aside>
  )
}
