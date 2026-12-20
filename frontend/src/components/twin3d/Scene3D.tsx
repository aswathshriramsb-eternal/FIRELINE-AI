import { useCallback, useEffect, useRef } from 'react'
import { Canvas, useFrame, useThree } from '@react-three/fiber'
import { OrbitControls } from '@react-three/drei'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import * as THREE from 'three'
import type { PredictionPayload, SimulationState, StaticForestData } from '../../types'
import { ENV_LAYERS, getEnvLayerDomain, type EnvGrid, type EnvLayerId } from '../../env'
import { Agents3D } from './Agents3D'
import { FireAndSmoke3D } from './FireAndSmoke3D'
import { ForestInstances } from './ForestInstances'
import { elevToY, getMinMaxElev } from './geo'
import { PredictionOverlay3D, type PredictionLayersConfig } from './PredictionOverlay3D'
import { TerrainMesh } from './TerrainMesh'

export type CameraPreset = 'perspective' | 'top' | 'ridge'

interface Scene3DProps {
  staticData: StaticForestData
  simState: SimulationState
  envGrid: EnvGrid
  surfaceLayer: EnvLayerId
  prediction: PredictionPayload | null
  predictionLayers: PredictionLayersConfig
  showVegetation: boolean
  elevationTint: boolean
  showRiskOverlay: boolean
  showIntensity: boolean
  showVectors: boolean
  cameraPreset: CameraPreset
  presetNonce: number
  trackedUnitId: number | null
  clickMode: 'inspect' | 'ignite'
  selectedCell: [number, number] | null
  onCellClick?: (row: number, col: number) => void
}

const PRESET_VIEWS: Record<CameraPreset, { pos: [number, number, number]; target: [number, number, number] }> = {
  perspective: { pos: [42, 34, 46], target: [0, 3.2, 0] },
  top: { pos: [0, 82, 0.01], target: [0, 2.0, 0] },
  ridge: { pos: [-38, 19, 34], target: [2, 3.8, -2] },
}

function CameraRig({
  preset,
  nonce,
  controlsRef,
  trackedUnitId,
  trackPosRef,
}: {
  preset: CameraPreset
  nonce: number
  controlsRef: React.RefObject<OrbitControlsImpl | null>
  trackedUnitId: number | null
  trackPosRef: React.RefObject<THREE.Vector3 | null>
}) {
  const { camera } = useThree()
  const goalPos = useRef<THREE.Vector3 | null>(null)
  const goalTarget = useRef<THREE.Vector3 | null>(null)

  useEffect(() => {
    if (trackedUnitId !== null) return
    const view = PRESET_VIEWS[preset]
    goalPos.current = new THREE.Vector3(...view.pos)
    goalTarget.current = new THREE.Vector3(...view.target)
  }, [preset, nonce, trackedUnitId])

  useEffect(() => {
    const ctrl = controlsRef.current
    if (!ctrl) return
    const cancel = () => {
      goalPos.current = null
      goalTarget.current = null
    }
    ctrl.addEventListener('start', cancel)
    return () => ctrl.removeEventListener('start', cancel)
  }, [controlsRef])

  useFrame((_, delta) => {
    const ctrl = controlsRef.current
    if (!ctrl) return
    const alpha = 1 - Math.exp(-5.0 * Math.min(delta, 0.05))

    if (trackedUnitId !== null && trackPosRef.current) {
      const target = trackPosRef.current
      ctrl.target.lerp(target, alpha)
      const desiredCam = target.clone().add(new THREE.Vector3(14, 12, 16))
      camera.position.lerp(desiredCam, alpha * 0.6)
      ctrl.update()
      return
    }

    if (!goalPos.current || !goalTarget.current) return
    camera.position.lerp(goalPos.current, alpha)
    ctrl.target.lerp(goalTarget.current, alpha)
    ctrl.update()
    if (camera.position.distanceTo(goalPos.current) < 0.15) {
      goalPos.current = null
      goalTarget.current = null
    }
  })

  return null
}

function WindCompass3D({ speedMs, toDeg, yHeight }: { speedMs: number; toDeg: number; yHeight: number }) {
  const rad = (toDeg * Math.PI) / 180
  return (
    <group position={[26, yHeight, -26]} rotation={[0, -rad, 0]}>
      {/* Arrow shaft pointing north when angle=0 (along -Z) */}
      <mesh position={[0, 0, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.22, 0.22, Math.min(6.5, 2.4 + speedMs * 0.3), 8]} />
        <meshStandardMaterial color="#fbbf24" emissive="#fbbf24" emissiveIntensity={0.7} />
      </mesh>
      <mesh position={[0, 0, -Math.min(3.8, 1.8 + speedMs * 0.15)]} rotation={[-Math.PI / 2, 0, 0]}>
        <coneGeometry args={[0.75, 1.5, 8]} />
        <meshStandardMaterial color="#f59e0b" emissive="#fbbf24" emissiveIntensity={0.9} />
      </mesh>
    </group>
  )
}

export function Scene3D({
  staticData,
  simState,
  envGrid,
  surfaceLayer,
  prediction,
  predictionLayers,
  showVegetation,
  elevationTint,
  showRiskOverlay,
  showIntensity,
  showVectors,
  cameraPreset,
  presetNonce,
  trackedUnitId,
  clickMode,
  selectedCell,
  onCellClick,
}: Scene3DProps) {
  const controlsRef = useRef<OrbitControlsImpl | null>(null)
  const trackPosRef = useRef<THREE.Vector3 | null>(null)

  const handleTrackTarget = useCallback((pos: THREE.Vector3) => {
    trackPosRef.current = pos.clone()
  }, [])

  const { min: minElev, max: maxElev } = getMinMaxElev(staticData.elevation)
  const compassY = elevToY(maxElev, minElev) + 4.5
  const isReal = Boolean(staticData.geo?.is_real_dem)
  const activeDomain = surfaceLayer !== 'terrain' ? getEnvLayerDomain(envGrid, surfaceLayer) : [0, 1]

  return (
    <div
      className={`relative w-full h-full rounded-lg border border-line overflow-hidden bg-[#0c131b] ${
        clickMode === 'ignite' ? 'cursor-crosshair' : ''
      }`}
    >
      <Canvas
        shadows="percentage"
        dpr={[1, 2]}
        camera={{ position: PRESET_VIEWS.perspective.pos, fov: 42, near: 0.5, far: 300 }}
        gl={{
          antialias: true,
          powerPreference: 'high-performance',
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.08,
        }}
      >
        <color attach="background" args={['#101924']} />
        <fog attach="fog" args={['#101924', 76, 175]} />

        <hemisphereLight args={['#b8d6f4', '#263122', 0.88]} />
        <directionalLight
          position={[45, 58, 32]}
          intensity={1.95}
          color="#fff1dc"
          castShadow
          shadow-mapSize={[2048, 2048]}
          shadow-camera-left={-40}
          shadow-camera-right={40}
          shadow-camera-top={40}
          shadow-camera-bottom={-40}
          shadow-camera-near={10}
          shadow-camera-far={160}
          shadow-bias={-0.0005}
        />
        <directionalLight position={[-38, 24, -40]} intensity={0.45} color="#7ea8d8" />

        <TerrainMesh
          staticData={staticData}
          simState={simState}
          envGrid={envGrid}
          elevationTint={elevationTint}
          surfaceLayer={surfaceLayer}
          showRiskOverlay={showRiskOverlay}
          selectedCell={selectedCell}
          onCellClick={onCellClick}
        />

        <ForestInstances
          staticData={staticData}
          fireState={simState.fire_state}
          visible={showVegetation}
        />

        <FireAndSmoke3D
          staticData={staticData}
          simState={simState}
          showIntensity={showIntensity}
        />

        <PredictionOverlay3D
          staticData={staticData}
          prediction={prediction}
          config={predictionLayers}
        />

        <Agents3D
          staticData={staticData}
          simState={simState}
          showVectors={showVectors}
          trackedUnitId={trackedUnitId}
          onTrackTarget={handleTrackTarget}
        />

        <WindCompass3D speedMs={simState.weather.speed_ms} toDeg={simState.weather.to_deg} yHeight={compassY} />

        <OrbitControls
          ref={controlsRef}
          makeDefault
          enableDamping
          dampingFactor={0.08}
          minDistance={8}
          maxDistance={115}
          maxPolarAngle={Math.PI * 0.48}
        />
        <CameraRig
          preset={cameraPreset}
          nonce={presetNonce}
          controlsRef={controlsRef}
          trackedUnitId={trackedUnitId}
          trackPosRef={trackPosRef}
        />
      </Canvas>

      {/* Subtle corner HUD */}
      <div className="pointer-events-none absolute top-3 left-3 max-w-[calc(100%-1.5rem)] truncate px-2.5 py-1 rounded-md bg-charcoal border border-line text-[11px] text-muted tabular-nums">
        <span className={isReal ? 'text-agent font-semibold' : 'text-depot font-semibold'}>
          {isReal ? 'NILGIRIS · Ooty–Coonoor (REAL DEM)' : 'SYNTHETIC DEMO'}
        </span>{' '}
        · Wind{' '}
        <span className="text-depot">{simState.weather.speed_ms.toFixed(1)} m/s → {Math.round(simState.weather.to_deg)}°</span> ·{' '}
        <span className="text-fire">{simState.weather.temp_c.toFixed(1)}°C</span> ·{' '}
        <span className="text-agent">{Math.round(simState.weather.humidity_pct)}% RH</span>
      </div>
      <div className="pointer-events-none absolute bottom-3 left-3 px-2.5 py-1 rounded bg-charcoal/85 border border-line text-[10px] text-muted">
        Drag: orbit · Scroll: zoom · Right-drag: pan · Click terrain:{' '}
        <span className={clickMode === 'ignite' ? 'text-fire font-semibold' : 'text-agent font-semibold'}>
          {clickMode === 'ignite' ? 'Ignite fire' : 'Inspect cell'}
        </span>
      </div>

      {/* Active environmental layer colourbar legend */}
      {surfaceLayer !== 'terrain' && (
        <div className="pointer-events-none absolute bottom-3 right-3 px-3 py-2 rounded bg-charcoal/90 border border-line text-[10px] backdrop-blur-xs min-w-[180px]">
          <div className="flex items-center justify-between text-ink font-medium mb-1">
            <span>{ENV_LAYERS[surfaceLayer].label}</span>
            <span className="text-muted">{ENV_LAYERS[surfaceLayer].unit}</span>
          </div>
          <div
            className="h-2 rounded-sm border border-white/10"
            style={{ background: ENV_LAYERS[surfaceLayer].gradientCss }}
          />
          <div className="flex items-center justify-between text-muted tabular-nums mt-0.5">
            <span>{activeDomain[0]}</span>
            <span>{activeDomain[1]}</span>
          </div>
        </div>
      )}
    </div>
  )
}
