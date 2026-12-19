import { useEffect, useMemo, useRef } from 'react'
import { useFrame } from '@react-three/fiber'
import * as THREE from 'three'
import type { SimulationState, StaticForestData } from '../../types'
import { cellToXZ, getMinMaxElev, GRID_N, mulberry32, sampleHeight } from './geo'

interface FireAndSmoke3DProps {
  staticData: StaticForestData
  simState: SimulationState
  showIntensity: boolean
}

const MAX_FLAMES = 4096
const MAX_SMOKE = 180
const MAX_PERIM = 1024

/**
 * GPU-instanced active 3D flames, fire-perimeter glow markers,
 * dynamic fire centroid warm light, and wind-driven smoke plumes.
 */
export function FireAndSmoke3D({ staticData, simState, showIntensity }: FireAndSmoke3DProps) {
  const { min: minElev } = useMemo(
    () => getMinMaxElev(staticData.elevation),
    [staticData.elevation],
  )

  const flameCoreRef = useRef<THREE.InstancedMesh | null>(null)
  const flameOuterRef = useRef<THREE.InstancedMesh | null>(null)
  const perimRef = useRef<THREE.InstancedMesh | null>(null)
  const smokeRef = useRef<THREE.InstancedMesh | null>(null)
  const fireLightRef = useRef<THREE.PointLight | null>(null)

  const dummy = useMemo(() => new THREE.Object3D(), [])
  const colorTmp = useMemo(() => new THREE.Color(), [])

  // Precompute active burning cells & perimeter cells whenever simulation state updates
  const activeData = useMemo(() => {
    const burns: Array<{ x: number; y: number; z: number; intensity: number; seed: number }> = []
    const perim: Array<{ x: number; y: number; z: number }> = []
    const st = simState.fire_state
    const inten = simState.fire_intensity
    let sumX = 0
    let sumY = 0
    let sumZ = 0

    for (let row = 0; row < GRID_N; row++) {
      for (let col = 0; col < GRID_N; col++) {
        const i = row * GRID_N + col
        if (st[i] !== 1) continue
        const [wx, wz] = cellToXZ(row, col)
        const wy = sampleHeight(staticData.elevation, minElev, row, col)
        const fInt = Math.max(0.18, Math.min(1.0, inten[i] || 0.5))
        burns.push({ x: wx, y: wy, z: wz, intensity: fInt, seed: (i * 17) % 97 })
        sumX += wx
        sumY += wy
        sumZ += wz

        // Perimeter check: adjacent to any unburned flammable cell
        const adj = [
          [row - 1, col], [row + 1, col], [row, col - 1], [row, col + 1],
        ]
        for (const [nr, nc] of adj) {
          if (nr >= 0 && nr < GRID_N && nc >= 0 && nc < GRID_N) {
            if (st[nr * GRID_N + nc] === 0) {
              perim.push({ x: wx, y: wy + 0.06, z: wz })
              break
            }
          }
        }
      }
    }

    const centroid: [number, number, number] | null =
      burns.length > 0
        ? [sumX / burns.length, sumY / burns.length + 2.8, sumZ / burns.length]
        : null

    return { burns, perim, centroid }
  }, [simState.fire_state, simState.fire_intensity, staticData.elevation, minElev])

  // Smoke particle seeds (rebuilt lightly when burning cells change)
  const smokeSeeds = useMemo(() => {
    const rng = mulberry32(4242 + simState.seed)
    if (activeData.burns.length === 0) return []
    const count = Math.min(MAX_SMOKE, Math.max(24, activeData.burns.length * 4))
    return Array.from({ length: count }, () => {
      const src = activeData.burns[Math.floor(rng() * activeData.burns.length)]
      return {
        ox: src.x + (rng() - 0.5) * 0.5,
        oy: src.y + 0.6,
        oz: src.z + (rng() - 0.5) * 0.5,
        phase: rng(),
        speed: 0.22 + rng() * 0.16,
        scaleBase: 0.5 + rng() * 0.55,
      }
    })
  }, [activeData.burns, simState.seed])

  // Update perimeter rings once per state change
  useEffect(() => {
    const pm = perimRef.current
    if (!pm) return
    const n = Math.min(MAX_PERIM, activeData.perim.length)
    pm.count = n
    for (let i = 0; i < n; i++) {
      const p = activeData.perim[i]
      dummy.position.set(p.x, p.y, p.z)
      dummy.rotation.set(-Math.PI / 2, 0, 0)
      dummy.scale.set(1, 1, 1)
      dummy.updateMatrix()
      pm.setMatrixAt(i, dummy.matrix)
    }
    pm.instanceMatrix.needsUpdate = true
  }, [activeData.perim, dummy])

  // Animate flickering 3D flames and wind-driven smoke smoothly via refs (zero React re-renders!)
  useFrame((state) => {
    const t = state.clock.elapsedTime
    const burns = activeData.burns
    const nb = Math.min(MAX_FLAMES, burns.length)

    if (flameCoreRef.current && flameOuterRef.current) {
      flameCoreRef.current.count = nb
      flameOuterRef.current.count = nb

      for (let i = 0; i < nb; i++) {
        const b = burns[i]
        const flick = 0.82 + 0.28 * Math.sin(t * 9.5 + b.seed) * Math.cos(t * 4.3 + b.x)
        const hScale = showIntensity ? 0.8 + b.intensity * 1.9 : 1.05
        const wScale = showIntensity ? 0.42 + b.intensity * 0.32 : 0.48

        // Outer orange/red flame cone
        dummy.position.set(b.x, b.y + 0.36 * hScale * flick, b.z)
        dummy.rotation.set(0, b.seed + t * 0.5, 0)
        dummy.scale.set(wScale, hScale * flick, wScale)
        dummy.updateMatrix()
        flameOuterRef.current.setMatrixAt(i, dummy.matrix)
        if (showIntensity && b.intensity >= 0.6) {
          colorTmp.setRGB(1.0, 0.22 + (1 - b.intensity) * 0.4, 0.08)
        } else {
          colorTmp.setRGB(1.0, 0.52, 0.08)
        }
        flameOuterRef.current.setColorAt(i, colorTmp)

        // Bright yellow inner core
        dummy.position.set(b.x, b.y + 0.22 * hScale * flick, b.z)
        dummy.scale.set(wScale * 0.56, hScale * 0.62 * flick, wScale * 0.56)
        dummy.updateMatrix()
        flameCoreRef.current.setMatrixAt(i, dummy.matrix)
      }
      flameOuterRef.current.instanceMatrix.needsUpdate = true
      if (flameOuterRef.current.instanceColor) flameOuterRef.current.instanceColor.needsUpdate = true
      flameCoreRef.current.instanceMatrix.needsUpdate = true
    }

    // Wind-driven smoke plume drift
    if (smokeRef.current) {
      const ns = smokeSeeds.length
      smokeRef.current.count = ns
      const rad = (simState.weather.to_deg * Math.PI) / 180
      const wxDir = Math.sin(rad)
      const wzDir = -Math.cos(rad)
      const windPush = 2.0 + simState.weather.speed_ms * 0.72

      for (let i = 0; i < ns; i++) {
        const s = smokeSeeds[i]
        const life = (s.phase + t * s.speed) % 1
        const drift = life * life * windPush
        const sway = Math.sin(t * 1.4 + i) * 0.35 * life
        const sc = s.scaleBase * (0.45 + life * 2.1)

        dummy.position.set(
          s.ox + wxDir * drift + wzDir * sway,
          s.oy + life * 7.5,
          s.oz + wzDir * drift - wxDir * sway,
        )
        dummy.rotation.set(life * 0.8, i, 0)
        dummy.scale.setScalar(sc)
        dummy.updateMatrix()
        smokeRef.current.setMatrixAt(i, dummy.matrix)

        const shade = 0.16 + life * 0.26
        colorTmp.setRGB(shade, shade, shade + 0.02)
        smokeRef.current.setColorAt(i, colorTmp)
      }
      smokeRef.current.instanceMatrix.needsUpdate = true
      if (smokeRef.current.instanceColor) smokeRef.current.instanceColor.needsUpdate = true
    }

    // Dynamic fire centroid point light glow
    if (fireLightRef.current) {
      if (activeData.centroid) {
        fireLightRef.current.position.set(...activeData.centroid)
        fireLightRef.current.intensity =
          Math.min(18, 4 + activeData.burns.length * 0.14) * (0.9 + 0.15 * Math.sin(t * 8))
      } else {
        fireLightRef.current.intensity = 0
      }
    }
  })

  return (
    <group>
      {/* Dynamic fire glow illuminating nearby ridges & smoke */}
      <pointLight ref={fireLightRef} color="#ff7a1a" distance={26} decay={2} intensity={0} />

      {/* Outer flame cones */}
      <instancedMesh ref={flameOuterRef} args={[undefined, undefined, MAX_FLAMES]} frustumCulled={false}>
        <coneGeometry args={[0.9, 1.0, 5]} />
        <meshBasicMaterial toneMapped={false} transparent opacity={0.9} />
      </instancedMesh>

      {/* Bright yellow inner flame cores */}
      <instancedMesh ref={flameCoreRef} args={[undefined, undefined, MAX_FLAMES]} frustumCulled={false}>
        <coneGeometry args={[0.68, 0.9, 5]} />
        <meshBasicMaterial color="#fde047" toneMapped={false} />
      </instancedMesh>

      {/* Glowing fire perimeter boundary markers */}
      <instancedMesh ref={perimRef} args={[undefined, undefined, MAX_PERIM]} frustumCulled={false}>
        <ringGeometry args={[0.42, 0.56, 8]} />
        <meshBasicMaterial color="#fb923c" transparent opacity={0.62} side={THREE.DoubleSide} />
      </instancedMesh>

      {/* Lightweight wind-driven smoke puffs */}
      <instancedMesh ref={smokeRef} args={[undefined, undefined, MAX_SMOKE]} frustumCulled={false}>
        <icosahedronGeometry args={[0.6, 0]} />
        <meshStandardMaterial roughness={1} metalness={0} transparent opacity={0.28} depthWrite={false} />
      </instancedMesh>
    </group>
  )
}
