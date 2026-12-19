import { ExternalLink, MapPin, Navigation, Phone, X } from 'lucide-react'

export type InspectedEntity =
  | {
      kind: 'terrain_cell'
      title: string
      lat?: number
      lon?: number
      elevationM: number
      slopeDeg?: number
      vegType?: string
      fuelLoad?: number
      moisturePct?: number
      row?: number
      col?: number
      cellId?: number
      fireState?: string
      step?: number
      fireIntensity?: number
      predictedRisk?: number
      predictedReason?: string
      dataSource: string
      dataConfidence?: number
    }
  | {
      kind: 'accommodation'
      name: string
      category: string
      lat: number
      lon: number
      elevM: number
      xKm: number
      zKm: number
      osmId?: number | null
      phone?: string | null
      website?: string | null
      dataSource: string
    }
  | {
      kind: 'road'
      name: string | null
      classification: string
      ref?: string | null
      lat: number
      lon: number
      osmId?: number | null
      dataSource: string
    }
  | {
      kind: 'building'
      buildingId: string
      classification: string
      lat: number
      lon: number
      elevM: number
      dataSource: string
    }
  | {
      kind: 'place'
      name: string
      category: string
      lat: number
      lon: number
      elevM: number
      xKm: number
      zKm: number
      dataSource: string
    }

interface CellInspectorProps {
  entity: InspectedEntity | null
  onClear: () => void
  onNavigateTo?: (xKm: number, zKm: number) => void
}

export function CellInspector({ entity, onClear, onNavigateTo }: CellInspectorProps) {
  return (
    <div className="bg-panel border border-line rounded-lg p-3">
      <div className="flex items-center justify-between gap-2 mb-1.5">
        <span className="text-[11px] font-semibold uppercase tracking-wider text-muted flex items-center gap-1.5">
          <MapPin className="w-3.5 h-3.5 text-purple-300" />
          Feature Inspector
        </span>
        {entity && (
          <button
            onClick={onClear}
            title="Clear selected feature"
            className="text-muted hover:text-ink cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

      {!entity ? (
        <p className="text-[11px] text-muted">
          Click any terrain cell, road, building, town, or accommodation marker to inspect its real dataset attributes.
        </p>
      ) : entity.kind === 'accommodation' ? (
        <div className="space-y-1.5 text-[11px] tabular-nums">
          <div className="font-semibold text-ink">{entity.name}</div>
          <div className="text-[10px] uppercase text-purple-300">
            Accommodation · {entity.category.replace('_', ' ')}
          </div>
          <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-line/60">
            <div><span className="text-muted">Lat:</span> {entity.lat}°N</div>
            <div><span className="text-muted">Lon:</span> {entity.lon}°E</div>
            <div><span className="text-muted">Elev:</span> {entity.elevM} m</div>
            {entity.osmId && <div><span className="text-muted">OSM:</span> #{entity.osmId}</div>}
          </div>
          {entity.phone && (
            <div className="flex items-center gap-1.5 text-emerald-300">
              <Phone className="w-3 h-3" /> {entity.phone}
            </div>
          )}
          {entity.website && (
            <a
              href={entity.website}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-1 text-sky-400 hover:underline truncate max-w-full"
            >
              <ExternalLink className="w-3 h-3 shrink-0" /> {entity.website}
            </a>
          )}
          <div className="flex items-center justify-between pt-1 border-t border-line/50 text-[10px] text-muted">
            <span>Source: {entity.dataSource}</span>
            {onNavigateTo && (
              <button
                onClick={() => onNavigateTo(entity.xKm, entity.zKm)}
                className="inline-flex items-center gap-1 text-sky-300 hover:underline cursor-pointer"
              >
                <Navigation className="w-3 h-3" /> Focus
              </button>
            )}
          </div>
        </div>
      ) : entity.kind === 'road' ? (
        <div className="space-y-1 text-[11px] tabular-nums">
          <div className="font-semibold text-ink">{entity.name || 'Unnamed Road Segment'}</div>
          <div className="text-[10px] uppercase text-amber-300">
            {entity.classification}{entity.ref ? ` · ${entity.ref}` : ''}
          </div>
          <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-line/60">
            <div><span className="text-muted">Lat:</span> {entity.lat}°N</div>
            <div><span className="text-muted">Lon:</span> {entity.lon}°E</div>
          </div>
          <div className="text-[10px] text-muted pt-1 border-t border-line/50">
            Source: {entity.dataSource}
          </div>
        </div>
      ) : entity.kind === 'building' ? (
        <div className="space-y-1 text-[11px] tabular-nums">
          <div className="font-semibold text-ink">Building {entity.buildingId}</div>
          <div className="text-[10px] uppercase text-sky-300">Class: {entity.classification}</div>
          <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-line/60">
            <div><span className="text-muted">Lat:</span> {entity.lat}°N</div>
            <div><span className="text-muted">Lon:</span> {entity.lon}°E</div>
            <div><span className="text-muted">Elev:</span> {entity.elevM} m</div>
          </div>
          <div className="text-[10px] text-muted pt-1 border-t border-line/50">
            Source: {entity.dataSource}
          </div>
        </div>
      ) : entity.kind === 'place' ? (
        <div className="space-y-1 text-[11px] tabular-nums">
          <div className="font-semibold text-ink">{entity.name}</div>
          <div className="text-[10px] uppercase text-emerald-300">{entity.category}</div>
          <div className="grid grid-cols-2 gap-1.5 pt-1 border-t border-line/60">
            <div><span className="text-muted">Lat:</span> {entity.lat}°N</div>
            <div><span className="text-muted">Lon:</span> {entity.lon}°E</div>
            <div><span className="text-muted">Elev:</span> {entity.elevM} m</div>
          </div>
          <div className="flex items-center justify-between pt-1 border-t border-line/50 text-[10px] text-muted">
            <span>Source: {entity.dataSource}</span>
            {onNavigateTo && (
              <button
                onClick={() => onNavigateTo(entity.xKm, entity.zKm)}
                className="inline-flex items-center gap-1 text-sky-300 hover:underline cursor-pointer"
              >
                <Navigation className="w-3 h-3" /> Focus
              </button>
            )}
          </div>
        </div>
      ) : (
        <div className="space-y-1 text-[11px] tabular-nums">
          <div className="font-semibold text-ink flex justify-between">
            <span>{entity.title}</span>
            {entity.fireState && <span className="uppercase text-[10px] text-fire">{entity.fireState}</span>}
          </div>
          <div className="grid grid-cols-2 gap-x-3 gap-y-1 pt-1 border-t border-line/60">
            {entity.lat !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Lat</span><span>{entity.lat.toFixed(5)}°</span></div>
            )}
            {entity.lon !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Lon</span><span>{entity.lon.toFixed(5)}°</span></div>
            )}
            {entity.row !== undefined && entity.col !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Row,Col</span><span>{entity.row}, {entity.col}</span></div>
            )}
            <div className="flex justify-between"><span className="text-muted">Elev</span><span>{entity.elevationM} m</span></div>
            {entity.slopeDeg !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Slope</span><span>{entity.slopeDeg}°</span></div>
            )}
            {entity.vegType && (
              <div className="flex justify-between col-span-2"><span className="text-muted">Veg</span><span className="truncate ml-2">{entity.vegType}</span></div>
            )}
            {entity.fuelLoad !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Fuel</span><span>{entity.fuelLoad}</span></div>
            )}
            {entity.moisturePct !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Moist</span><span>{entity.moisturePct}%</span></div>
            )}
            {entity.step !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Step</span><span>{entity.step}</span></div>
            )}
            {entity.fireIntensity !== undefined && entity.fireIntensity > 0 && (
              <div className="flex justify-between"><span className="text-muted">Intensity</span><span>{entity.fireIntensity}</span></div>
            )}
            {entity.predictedRisk !== undefined && (
              <div className="flex justify-between"><span className="text-muted">Risk</span><span className="text-purple-300">{entity.predictedRisk}</span></div>
            )}
          </div>
          {entity.predictedReason && (
            <p className="text-[10px] text-purple-200/90 bg-purple-950/25 border border-purple-500/35 rounded p-1.5">
              {entity.predictedReason}
            </p>
          )}
          <div className="text-[10px] text-muted pt-1 border-t border-line/50">
            Source: {entity.dataSource}
          </div>
        </div>
      )}
    </div>
  )
}
