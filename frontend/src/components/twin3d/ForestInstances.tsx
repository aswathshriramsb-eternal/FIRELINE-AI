import { useEffect, useMemo, useRef } from 'react'
import * as THREE from 'three'
import type { StaticForestData } from '../../types'
import { cellToXZ, getMinMaxElev, GRID_N, mulberry32, sampleHeight } from './geo'

interface ForestInstancesProps {
  staticData: StaticForestData
  fireState: number[]
  visible: boolean
}

interface TransformRecord {
  cellIdx: number
  x: number
  y: number
  z: number
  sx: number
  sy: number
  sz: number
  rotY: number
  color: THREE.Color
}

/**
 * GPU-instanced 3D forest, shrubs, grassland tufts, settlements, and command depot.
 * Dynamically clears/chars trees on burned (state=2) and firebreak (state=3) cells.
 */
export function ForestInstances({ staticData, fireState, visible }: ForestInstancesProps) {
  const { min: minElev } = useMemo(
    () => getMinMaxElev(staticData.elevation),
    [staticData.elevation],
  )

  const coniferLowerRef = useRef<THREE.InstancedMesh | null>(null)
  const coniferUpperRef = useRef<THREE.InstancedMesh | null>(null)
  const broadleafRef = useRef<THREE.InstancedMesh | null>(null)
  const trunkRef = useRef<THREE.InstancedMesh | null>(null)
  const shrubRef = useRef<THREE.InstancedMesh | null>(null)
  const grassRef = useRef<THREE.InstancedMesh | null>(null)
  const houseRef = useRef<THREE.InstancedMesh | null>(null)
  const roofRef = useRef<THREE.InstancedMesh | null>(null)

  const data = useMemo(() => {
    const rng = mulberry32(202601)
    const conifers: TransformRecord[] = []
    const broadleafs: TransformRecord[] = []
    const trunks: TransformRecord[] = []
    const shrubs: TransformRecord[] = []
    const grasses: TransformRecord[] = []
    const houses: TransformRecord[] = []

    const [depR, depC] = staticData.depot

    for (let row = 0; row < GRID_N; row++) {
      for (let col = 0; col < GRID_N; col++) {
        const i = row * GRID_N + col
        const vt = staticData.veg_type[i]
        const dens = staticData.vegetation_density[i]
        const isRoad = staticData.dist_road_m[i] <= 65
        if (vt === 0) continue
        if (Math.hypot(row - depR, col - depC) <= 1.2) continue

        if (vt === 5) {
          const h = sampleHeight(staticData.elevation, minElev, row, col)
          const [wx, wz] = cellToXZ(row, col)
          const scale = 0.42 + rng() * 0.22
          const colVar = new THREE.Color().setHSL(0.09, 0.14, 0.72 + rng() * 0.14)
          houses.push({
            cellIdx: i,
            x: wx + (rng() - 0.5) * 0.18,
            y: h,
            z: wz + (rng() - 0.5) * 0.18,
            sx: scale,
            sy: 0.34 + rng() * 0.24,
            sz: scale * (0.85 + rng() * 0.3),
            rotY: Math.floor(rng() * 4) * (Math.PI / 2) + (rng() - 0.5) * 0.15,
            color: colVar,
          })
          continue
        }

        if (isRoad) continue

        if (vt === 4) {
          const count = dens > 0.72 ? 3 : dens > 0.45 ? 2 : 1
          for (let k = 0; k < count; k++) {
            const rr = row + (rng() - 0.5) * 0.78
            const cc = col + (rng() - 0.5) * 0.78
            const h = sampleHeight(staticData.elevation, minElev, rr, cc)
            const [wx, wz] = cellToXZ(rr, cc)
            const sc = 0.78 + rng() * 0.48
            const tint = new THREE.Color().setHSL(0.35 + (rng() - 0.5) * 0.04, 0.45, 0.20 + rng() * 0.07)
            conifers.push({ cellIdx: i, x: wx, y: h, z: wz, sx: sc, sy: sc * (0.95 + rng() * 0.25), sz: sc, rotY: rng() * Math.PI * 2, color: tint })
            trunks.push({ cellIdx: i, x: wx, y: h + 0.16 * sc, z: wz, sx: 0.065 * sc, sy: 0.34 * sc, sz: 0.065 * sc, rotY: 0, color: new THREE.Color('#4a3525') })
          }
        } else if (vt === 3) {
          const count = dens > 0.65 ? 2 : 1
          for (let k = 0; k < count; k++) {
            const rr = row + (rng() - 0.5) * 0.78
            const cc = col + (rng() - 0.5) * 0.78
            const h = sampleHeight(staticData.elevation, minElev, rr, cc)
            const [wx, wz] = cellToXZ(rr, cc)
            const sc = 0.68 + rng() * 0.40
            if (rng() < 0.32) {
              const tint = new THREE.Color().setHSL(0.33 + (rng() - 0.5) * 0.04, 0.44, 0.23 + rng() * 0.08)
              conifers.push({ cellIdx: i, x: wx, y: h, z: wz, sx: sc, sy: sc, sz: sc, rotY: rng() * Math.PI * 2, color: tint })
            } else {
              const tint = new THREE.Color().setHSL(0.29 + (rng() - 0.5) * 0.05, 0.42, 0.26 + rng() * 0.10)
              broadleafs.push({ cellIdx: i, x: wx, y: h + 0.42 * sc, z: wz, sx: sc * (0.95 + rng() * 0.2), sy: sc * (0.85 + rng() * 0.25), sz: sc * (0.95 + rng() * 0.2), rotY: rng() * Math.PI * 2, color: tint })
            }
            trunks.push({ cellIdx: i, x: wx, y: h + 0.16 * sc, z: wz, sx: 0.06 * sc, sy: 0.34 * sc, sz: 0.06 * sc, rotY: 0, color: new THREE.Color('#533a27') })
          }
        } else if (vt === 2) {
          const count = dens > 0.6 ? 2 : 1
          for (let k = 0; k < count; k++) {
            const rr = row + (rng() - 0.5) * 0.8
            const cc = col + (rng() - 0.5) * 0.8
            const h = sampleHeight(staticData.elevation, minElev, rr, cc)
            const [wx, wz] = cellToXZ(rr, cc)
            const sc = 0.45 + rng() * 0.35
            const tint = new THREE.Color().setHSL(0.25 + (rng() - 0.5) * 0.05, 0.38, 0.29 + rng() * 0.09)
            shrubs.push({ cellIdx: i, x: wx, y: h + 0.08 * sc, z: wz, sx: sc, sy: sc * 0.65, sz: sc, rotY: rng() * Math.PI * 2, color: tint })
          }
        } else if (vt === 1 && rng() < 0.72) {
          const rr = row + (rng() - 0.5) * 0.75
          const cc = col + (rng() - 0.5) * 0.75
          const h = sampleHeight(staticData.elevation, minElev, rr, cc)
          const [wx, wz] = cellToXZ(rr, cc)
          const sc = 0.42 + rng() * 0.32
          const tint = new THREE.Color().setHSL(0.20 + (rng() - 0.5) * 0.04, 0.42, 0.36 + rng() * 0.10)
          grasses.push({ cellIdx: i, x: wx, y: h + 0.04, z: wz, sx: sc, sy: sc * 0.55, sz: sc, rotY: rng() * Math.PI * 2, color: tint })
        }
      }
    }

    return { conifers, broadleafs, trunks, shrubs, grasses, houses }
  }, [staticData, minElev])

  // Static houses initialized once
  useEffect(() => {
    const dummy = new THREE.Object3D()
    const applyHouses = (
      mesh: THREE.InstancedMesh | null,
      yOffsetFn: (r: TransformRecord) => number,
      scaleMul: [number, number, number] = [1, 1, 1],
    ) => {
      if (!mesh) return
      data.houses.forEach((it, idx) => {
        const fs = fireState[it.cellIdx]
        dummy.position.set(it.x, yOffsetFn(it), it.z)
        dummy.rotation.set(0, it.rotY, 0)
        dummy.scale.set(it.sx * scaleMul[0], it.sy * scaleMul[1], it.sz * scaleMul[2])
        dummy.updateMatrix()
        mesh.setMatrixAt(idx, dummy.matrix)
        mesh.setColorAt(idx, fs === 2 ? new THREE.Color('#27272a') : it.color)
      })
      mesh.instanceMatrix.needsUpdate = true
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
    }
    applyHouses(houseRef.current, (r) => r.y + r.sy * 0.5)
    applyHouses(roofRef.current, (r) => r.y + r.sy + 0.14, [1.12, 1.0, 1.12])
  }, [data.houses, fireState])

  // Update dynamic vegetation instances when fire consumes/clears cells
  useEffect(() => {
    const dummy = new THREE.Object3D()
    const charred = new THREE.Color('#262220')

    const applyVeg = (
      mesh: THREE.InstancedMesh | null,
      items: TransformRecord[],
      yOffsetFn: (r: TransformRecord) => number = (r) => r.y,
      scaleMul: [number, number, number] = [1, 1, 1],
      keepCharredTrunk = false,
    ) => {
      if (!mesh) return
      items.forEach((it, idx) => {
        const fs = fireState[it.cellIdx]
        if (fs === 3) {
          // Cleared firebreak: hide completely
          dummy.scale.set(0, 0, 0)
          dummy.updateMatrix()
          mesh.setMatrixAt(idx, dummy.matrix)
          return
        }
        if (fs === 2) {
          if (keepCharredTrunk) {
            dummy.position.set(it.x, it.y, it.z)
            dummy.rotation.set(0, it.rotY, 0)
            dummy.scale.set(it.sx * 0.8, it.sy * 0.72, it.sz * 0.8)
            dummy.updateMatrix()
            mesh.setMatrixAt(idx, dummy.matrix)
            mesh.setColorAt(idx, charred)
          } else {
            dummy.scale.set(0, 0, 0)
            dummy.updateMatrix()
            mesh.setMatrixAt(idx, dummy.matrix)
          }
          return
        }
        dummy.position.set(it.x, yOffsetFn(it), it.z)
        dummy.rotation.set(0, it.rotY, 0)
        dummy.scale.set(it.sx * scaleMul[0], it.sy * scaleMul[1], it.sz * scaleMul[2])
        dummy.updateMatrix()
        mesh.setMatrixAt(idx, dummy.matrix)
        mesh.setColorAt(idx, fs === 1 ? new THREE.Color('#5a2612') : it.color)
      })
      mesh.instanceMatrix.needsUpdate = true
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true
    }

    applyVeg(coniferLowerRef.current, data.conifers, (r) => r.y + 0.48 * r.sy, [0.95, 1.0, 0.95])
    applyVeg(coniferUpperRef.current, data.conifers, (r) => r.y + 0.85 * r.sy, [0.68, 0.85, 0.68])
    applyVeg(broadleafRef.current, data.broadleafs)
    applyVeg(trunkRef.current, data.trunks, (r) => r.y, [1, 1, 1], true)
    applyVeg(shrubRef.current, data.shrubs)
    applyVeg(grassRef.current, data.grasses)
  }, [data, fireState])

  const [depR, depC] = staticData.depot
  const [depX, depZ] = cellToXZ(depR, depC)
  const depY = sampleHeight(staticData.elevation, minElev, depR, depC)

  return (
    <group>
      <group visible={visible}>
        {data.conifers.length > 0 && (
          <instancedMesh ref={coniferLowerRef} args={[undefined, undefined, data.conifers.length]} castShadow receiveShadow>
            <coneGeometry args={[0.34, 0.72, 6]} />
            <meshStandardMaterial roughness={0.86} metalness={0.02} />
          </instancedMesh>
        )}
        {data.conifers.length > 0 && (
          <instancedMesh ref={coniferUpperRef} args={[undefined, undefined, data.conifers.length]} castShadow>
            <coneGeometry args={[0.28, 0.62, 6]} />
            <meshStandardMaterial roughness={0.84} metalness={0.02} />
          </instancedMesh>
        )}
        {data.broadleafs.length > 0 && (
          <instancedMesh ref={broadleafRef} args={[undefined, undefined, data.broadleafs.length]} castShadow receiveShadow>
            <dodecahedronGeometry args={[0.31, 0]} />
            <meshStandardMaterial roughness={0.82} metalness={0.02} />
          </instancedMesh>
        )}
        {data.trunks.length > 0 && (
          <instancedMesh ref={trunkRef} args={[undefined, undefined, data.trunks.length]}>
            <cylinderGeometry args={[0.6, 0.9, 1.0, 5]} />
            <meshStandardMaterial roughness={0.95} />
          </instancedMesh>
        )}
        {data.shrubs.length > 0 && (
          <instancedMesh ref={shrubRef} args={[undefined, undefined, data.shrubs.length]} receiveShadow>
            <dodecahedronGeometry args={[0.26, 0]} />
            <meshStandardMaterial roughness={0.9} />
          </instancedMesh>
        )}
        {data.grasses.length > 0 && (
          <instancedMesh ref={grassRef} args={[undefined, undefined, data.grasses.length]}>
            <coneGeometry args={[0.22, 0.3, 4]} />
            <meshStandardMaterial roughness={0.92} />
          </instancedMesh>
        )}
      </group>

      {data.houses.length > 0 && (
        <group>
          <instancedMesh ref={houseRef} args={[undefined, undefined, data.houses.length]} castShadow receiveShadow>
            <boxGeometry args={[1, 1, 1]} />
            <meshStandardMaterial roughness={0.75} metalness={0.05} />
          </instancedMesh>
          <instancedMesh ref={roofRef} args={[undefined, undefined, data.houses.length]} castShadow>
            <coneGeometry args={[0.68, 0.32, 4]} />
            <meshStandardMaterial roughness={0.82} />
          </instancedMesh>
        </group>
      )}

      {/* Command Depot at (58, 8) */}
      <group position={[depX, depY, depZ]}>
        <mesh position={[0, 0.08, 0]} receiveShadow>
          <cylinderGeometry args={[1.05, 1.15, 0.16, 16]} />
          <meshStandardMaterial color="#2b313a" roughness={0.75} metalness={0.2} />
        </mesh>
        <mesh position={[0, 0.17, 0]} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.68, 0.84, 24]} />
          <meshBasicMaterial color="#fbbf24" />
        </mesh>
        <mesh position={[-0.75, 0.38, -0.65]} castShadow>
          <boxGeometry args={[0.8, 0.52, 0.65]} />
          <meshStandardMaterial color="#cbd5e1" roughness={0.6} metalness={0.15} />
        </mesh>
        <mesh position={[0.7, 0.65, -0.55]}>
          <cylinderGeometry args={[0.04, 0.06, 1.1, 6]} />
          <meshStandardMaterial color="#94a3b8" metalness={0.5} roughness={0.4} />
        </mesh>
        <mesh position={[0.7, 1.25, -0.55]}>
          <sphereGeometry args={[0.14, 12, 12]} />
          <meshStandardMaterial color="#fbbf24" emissive="#fbbf24" emissiveIntensity={1.6} />
        </mesh>
      </group>
    </group>
  )
}
