import { BrainCircuit, CloudFog, Trees, Truck } from 'lucide-react'
import type { PredictionPayload, SimulationState, StaticForestData } from '../types'
import { AIPredictionsView } from './AIPredictionsView'
import { EnvironmentalView } from './EnvironmentalView'
import { HazardsView } from './HazardsView'
import { ResourceOpsView } from './ResourceOpsView'

export type AIIntelligenceSubView = 'risk' | 'fuel' | 'resources' | 'hazards'

interface AIIntelligenceHubProps {
  subView: AIIntelligenceSubView
  onSubViewChange: (v: AIIntelligenceSubView) => void
  prediction: PredictionPayload | null
  horizon: number
  onHorizonChange: (h: number) => void
  simState: SimulationState
  staticData: StaticForestData
  onOpenCompare: () => void
}

const SUB_VIEWS: Array<{
  id: AIIntelligenceSubView
  label: string
  models: string
  icon: typeof BrainCircuit
}> = [
  { id: 'risk', label: 'Ignition & Spread', models: 'Models 01–04', icon: BrainCircuit },
  { id: 'fuel', label: 'Fuel & Terrain', models: 'Model 06', icon: Trees },
  { id: 'resources', label: 'Resource Dispatch', models: 'Model 05', icon: Truck },
  { id: 'hazards', label: 'Smoke, Routes & Recovery', models: 'Models 07, 09, 12', icon: CloudFog },
]

export function AIIntelligenceHub({
  subView,
  onSubViewChange,
  prediction,
  horizon,
  onHorizonChange,
  simState,
  staticData,
  onOpenCompare,
}: AIIntelligenceHubProps) {
  return (
    <div className="flex-1 min-h-0 flex flex-col">
      {/* Structured Intelligence Module Switcher */}
      <div className="shrink-0 bg-charcoal/80 border-b border-line px-4 lg:px-6 py-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-1.5">
          {SUB_VIEWS.map(({ id, label, models, icon: Icon }) => {
            const active = subView === id
            return (
              <button
                key={id}
                onClick={() => onSubViewChange(id)}
                className={`inline-flex items-center gap-2 px-3 py-1.5 rounded-md text-xs transition-colors cursor-pointer border ${
                  active
                    ? 'bg-panel border-risk/50 text-ink font-semibold'
                    : 'bg-transparent border-transparent text-muted hover:text-ink hover:bg-panel/50'
                }`}
              >
                <Icon className={`w-3.5 h-3.5 ${active ? 'text-risk' : 'text-muted'}`} />
                <span>{label}</span>
                <span className="text-[10px] text-muted font-mono hidden sm:inline">({models})</span>
              </button>
            )
          })}
        </div>
        <span className="text-[11px] text-muted">
          Predictions remain strictly isolated from ground-truth fire states
        </span>
      </div>

      {/* Active Intelligence Workspace */}
      <div className="flex-1 min-h-0 overflow-y-auto">
        {subView === 'risk' && (
          <div className="nexus-enter p-4 lg:p-6 max-w-7xl w-full mx-auto">
            <AIPredictionsView
              prediction={prediction}
              horizon={horizon}
              onHorizonChange={onHorizonChange}
            />
          </div>
        )}
        {subView === 'fuel' && (
          <div className="nexus-enter">
            <EnvironmentalView simState={simState} staticData={staticData} />
          </div>
        )}
        {subView === 'resources' && (
          <div className="nexus-enter">
            <ResourceOpsView simState={simState} onOpenCompare={onOpenCompare} />
          </div>
        )}
        {subView === 'hazards' && (
          <div className="nexus-enter">
            <HazardsView />
          </div>
        )}
      </div>
    </div>
  )
}
