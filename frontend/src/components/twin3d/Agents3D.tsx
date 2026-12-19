import { useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import { Line } from '@react-three/drei'
import * as THREE from 'three'
import type { FireUnit, SimulationState, StaticForestData } from '../../types'
import { cellToXZ, getMinMaxElev, sampleHeight } from './geo'

interface Agents3DProps {
  staticData: StaticForestData
  simState: SimulationState
  showVectors: boolean
  trackedUnitId: number | null
  onTrackTarget?: (pos: THREE.Vector3) => void
}

function UnitMesh({
  unit,
  elev,
  minElev,
  isTracked,
  onTrackTarget,
}: {
  unit: FireUnit
  elev: number[]
  minElev: number
  isTracked: boolean
  onTrackTarget?: (pos: THREE.Vector3) => void
}) {
  const groupRef = useRef<THREE.Group | null>(null)
  const rotorRef = useRef<THREE.Mesh | null>(null)
  const ringRef = useRef<THREE.Mesh | null>(null)
  const curPos = useRef<THREE.Vector3 | null>(null)
  const goalPos = useMemo(() => {
    const [wx, wz] = cellToXZ(unit.y, unit.x)
    const groundY = sampleHeight(elev, minElev, unit.y, unit.x)
    const hover = unit.kind === 'heli' ? 3.8 : 0.16
    return new THREE.Vector3(wx, groundY + hover, wz)
  }, [unit.y, unit.x, unit.kind, elev, minElev])

  useFrame((state, delta) => {
    const g = groupRef.current
    if (!g) return
    if (!curPos.current) {
      curPos.current = goalPos.clone()
      g.position.copy(goalPos)
    } else {
      const dx = goalPos.x - curPos.current.x
      const dz = goalPos.z - curPos.current.z
      if (Math.hypot(dx, dz) > 0.05) {
        g.rotation.y = Math.atan2(dx, dz)
      }
      const alpha = 1 - Math.exp(-5.5 * Math.min(delta, 0.05))
      curPos.current.lerp(goalPos, alpha)
      g.position.copy(curPos.current)
      if (unit.kind === 'heli') {
        g.position.y += Math.sin(state.clock.elapsedTime * 3.5 + unit.id) * 0.18
      }
    }

    if (rotorRef.current) {
      rotorRef.current.rotation.y += delta * 24
    }
    if (ringRef.current) {
      const pulse = 1 + 0.35 * Math.sin(state.clock.elapsedTime * 8 + unit.id)
      ringRef.current.scale.set(pulse, pulse, 1)
    }
    if (isTracked && onTrackTarget) {
      onTrackTarget(g.position)
    }
  })

  const bodyColor = unit.charges > 0 ? '#38bdf8' : '#64748b'

  return (
    <group ref={groupRef}>
      {unit.kind === 'engine' ? (
        <group>
          {/* Chassis */}
          <mesh position={[0, 0.22, 0]} castShadow>
            <boxGeometry args={[0.62, 0.38, 1.05]} />
            <meshStandardMaterial color={bodyColor} roughness={0.35} metalness={0.45} />
          </mesh>
          {/* Cab */}
          <mesh position={[0, 0.45, 0.22]} castShadow>
            <boxGeometry args={[0.56, 0.32, 0.48]} />
            <meshStandardMaterial color="#e0f2fe" roughness={0.3} metalness={0.2} />
          </mesh>
          {/* Lightbar */}
          <mesh position={[0, 0.65, 0.22]}>
            <boxGeometry args={[0.42, 0.08, 0.12]} />
            <meshStandardMaterial color="#38bdf8" emissive="#38bdf8" emissiveIntensity={unit.acted ? 2.4 : 1.1} />
          </mesh>
        </group>
      ) : unit.kind === 'crew' ? (
        <group>
          {/* Tactical base marker */}
          <mesh position={[0, 0.16, 0]} castShadow>
            <boxGeometry args={[0.72, 0.28, 0.72]} />
            <meshStandardMaterial color={bodyColor} roughness={0.45} metalness={0.35} />
          </mesh>
          {/* Beacon pillar */}
          <mesh position={[0, 0.52, 0]}>
            <cylinderGeometry args={[0.14, 0.22, 0.5, 6]} />
            <meshStandardMaterial color="#e0f2fe" emissive="#38bdf8" emissiveIntensity={unit.acted ? 2.0 : 0.7} />
          </mesh>
        </group>
      ) : (
        <group>
          {/* Helicopter fuselage */}
          <mesh position={[0, 0, 0]} castShadow>
            <boxGeometry args={[0.58, 0.44, 1.25]} />
            <meshStandardMaterial color={bodyColor} roughness={0.3} metalness={0.55} />
          </mesh>
          {/* Tail boom */}
          <mesh position={[0, 0.06, -0.95]} castShadow>
            <boxGeometry args={[0.16, 0.18, 0.95]} />
            <meshStandardMaterial color="#0ea5e9" roughness={0.35} metalness={0.5} />
          </mesh>
          {/* Spinning main rotor */}
          <mesh ref={rotorRef} position={[0, 0.34, 0.08]}>
            <boxGeometry args={[2.3, 0.04, 0.18]} />
            <meshStandardMaterial color="#e2e8f0" roughness={0.4} metalness={0.6} />
          </mesh>
          {/* Underbelly beacon */}
          <mesh position={[0, -0.26, 0.2]}>
            <sphereGeometry args={[0.14, 8, 8]} />
            <meshStandardMaterial color="#38bdf8" emissive="#38bdf8" emissiveIntensity={unit.acted ? 2.8 : 1.3} />
          </mesh>
        </group>
      )}

      {/* Suppression action pulse halo */}
      {unit.acted && (
        <mesh
          ref={ringRef}
          position={[0, unit.kind === 'heli' ? -3.4 : 0.08, 0]}
          rotation={[-Math.PI / 2, 0, 0]}
        >
          <ringGeometry args={[1.25, 1.65, 24]} />
          <meshBasicMaterial color="#38bdf8" transparent opacity={0.75} side={THREE.DoubleSide} />
        </mesh>
      )}
    </group>
  )
}

export function Agents3D({
  staticData,
  simState,
  showVectors,
  trackedUnitId,
  onTrackTarget,
}: Agents3DProps) {
  const { min: minElev } = useMemo(
    () => getMinMaxElev(staticData.elevation),
    [staticData.elevation],
  )

  return (
    <group>
      {simState.units.map((u) => (
        <group key={u.id}>
          <UnitMesh
            unit={u}
            elev={staticData.elevation}
            minElev={minElev}
            isTracked={trackedUnitId === u.id}
            onTrackTarget={onTrackTarget}
          />
          {showVectors && u.target && (
            <TargetVector
              unit={u}
              elev={staticData.elevation}
              minElev={minElev}
            />
          )}
        </group>
      ))}
    </group>
  )
}

function TargetVector({
  unit,
  elev,
  minElev,
}: {
  unit: FireUnit
  elev: number[]
  minElev: number
}) {
  const points = useMemo<[number, number, number][]>(() => {
    if (!unit.target) return []
    const [sx, sz] = cellToXZ(unit.y, unit.x)
    const sy = sampleHeight(elev, minElev, unit.y, unit.x) + (unit.kind === 'heli' ? 3.8 : 0.5)
    const [tx, tz] = cellToXZ(unit.target[0], unit.target[1])
    const ty = sampleHeight(elev, minElev, unit.target[0], unit.target[1]) + 0.5
    const mx = (sx + tx) / 2
    const mz = (sz + tz) / 2
    const dist = Math.hypot(tx - sx, tz - sz)
    const my = Math.max(sy, ty) + Math.min(6.5, 1.2 + dist * 0.12)
    const curve = new THREE.QuadraticBezierCurve3(
      new THREE.Vector3(sx, sy, sz),
      new THREE.Vector3(mx, my, mz),
      new THREE.Vector3(tx, ty, tz),
    )
    return curve.getPoints(18).map((v) => [v.x, v.y, v.z] as [number, number, number])
  }, [unit.y, unit.x, unit.target, unit.kind, elev, minElev])

  if (points.length === 0) return null
  const color = unit.mode === 'break' ? '#d2b06a' : unit.mode === 'refill' ? '#fbbf24' : '#38bdf8'
  return <Line points={points} color={color} lineWidth={1.6} dashed dashSize={0.9} gapSize={0.6} transparent opacity={0.78} />
}
