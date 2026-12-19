import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { Canvas, useFrame, useThree, type ThreeEvent } from '@react-three/fiber'
import { Html, Line, OrbitControls } from '@react-three/drei'
import type { OrbitControls as OrbitControlsImpl } from 'three-stdlib'
import * as THREE from 'three'
import { api } from '../../api'
import type {
  DistrictAccommodation,
  DistrictOverviewData,
  DistrictPlace,
  LocalBuildingsResponse,
  ZoomScaleLevel,
} from '../../types'
import type { LayerStateMap } from '../../layers/layerRegistry'
import type { InspectedEntity } from '../CellInspector'
import { DynamicLegend } from '../DynamicLegend'
import { altitudeRGB, mulberry32 } from './geo'

export interface SelectedAreaInfo {
  centerLat: number
  centerLon: number
  xKm: number
  zKm: number
  elevM: number
}

interface DistrictExplorer3DProps {
  overview: DistrictOverviewData
  layerState: LayerStateMap
  selectAreaMode: boolean
  selectedArea: SelectedAreaInfo | null
  selectedEntity: InspectedEntity | null
  cameraCommand: { preset: ZoomScaleLevel | 'reset' | 'focus'; nonce: number; focusKm?: [number, number] }
  onZoomScaleChange: (scale: ZoomScaleLevel, camDistKm: number) => void
  onLocalLoadingChange?: (loading: boolean) => void
  onSelectArea: (area: SelectedAreaInfo) => void
  onInspectEntity: (entity: InspectedEntity) => void
}

// 1 world unit = 1 km horizontally; vertical relief scaled smoothly for district-wide readability
const DIST_ELEV_SCALE = 0.0042 // 1000 m = 4.2 world units (realistic Nilgiris mountain relief)

function sampleDistrictElev(ov: DistrictOverviewData, xKm: number, zKm: number): number {
  const halfW = ov.width_km / 2
  const halfH = ov.height_km / 2
  const colF = Math.max(0, Math.min(ov.cols - 1.001, ((xKm + halfW) / ov.width_km) * (ov.cols - 1)))
  const rowF = Math.max(0, Math.min(ov.rows - 1.001, ((zKm + halfH) / ov.height_km) * (ov.rows - 1)))
  const r0 = Math.floor(rowF)
  const c0 = Math.floor(colF)
  const r1 = Math.min(ov.rows - 1, r0 + 1)
  const c1 = Math.min(ov.cols - 1, c0 + 1)
  const fr = rowF - r0
  const fc = colF - c0
  const e00 = ov.elevation[r0 * ov.cols + c0] ?? ov.elev_min_m
  const e01 = ov.elevation[r0 * ov.cols + c1] ?? ov.elev_min_m
  const e10 = ov.elevation[r1 * ov.cols + c0] ?? ov.elev_min_m
  const e11 = ov.elevation[r1 * ov.cols + c1] ?? ov.elev_min_m
  const ex0 = e00 * (1 - fc) + e01 * fc
  const ex1 = e10 * (1 - fc) + e11 * fc
  return ex0 * (1 - fr) + ex1 * fr
}

function elevKmY(elevM: number, minElevM: number): number {
  return (elevM - minElevM) * DIST_ELEV_SCALE
}

/** Approximate local lat/lon from district center-relative km (for instant UI feedback). */
function kmToLatLon(ov: DistrictOverviewData, xKm: number, zKm: number): [number, number] {
  const [cLat, cLon] = ov.center_latlon
  const lat = cLat - zKm / 110.574
  const lon = cLon + xKm / (111.32 * Math.cos((cLat * Math.PI) / 180))
  return [Number(lat.toFixed(5)), Number(lon.toFixed(5))]
}

function latLonToKm(ov: DistrictOverviewData, lat: number, lon: number): [number, number] {
  const [cLat, cLon] = ov.center_latlon
  const zKm = (cLat - lat) * 110.574
  const xKm = (lon - cLon) * (111.32 * Math.cos((cLat * Math.PI) / 180))
  return [xKm, zKm]
}

const WC_RGB: Record<number, [number, number, number]> = {
  10: [0.11, 0.29, 0.15], // Tree cover
  20: [0.26, 0.40, 0.19], // Shrubland
  30: [0.40, 0.49, 0.23], // Grassland
  40: [0.47, 0.50, 0.22], // Cropland / tea
  50: [0.58, 0.54, 0.48], // Built-up
  60: [0.45, 0.43, 0.40], // Bare
  80: [0.12, 0.31, 0.48], // Water
}

function lerpStop(
  v: number,
  lo: number,
  hi: number,
  c0: [number, number, number],
  c1: [number, number, number],
): [number, number, number] {
  const t = hi <= lo ? 0 : Math.max(0, Math.min(1, (v - lo) / (hi - lo)))
  return [c0[0] + (c1[0] - c0[0]) * t, c0[1] + (c1[1] - c0[1]) * t, c0[2] + (c1[2] - c0[2]) * t]
}

function DistrictTerrain({
  ov,
  layerState,
  onTerrainClick,
}: {
  ov: DistrictOverviewData
  layerState: LayerStateMap
  onTerrainClick: (xKm: number, zKm: number) => void
}) {
  const showSlope = layerState.terrain_slope.visible
  const showElev = layerState.terrain_elevation.visible
  const showVegClass = layerState.env_veg_class.visible
  const showGrass = layerState.env_grassland.visible
  const showAg = layerState.env_agricultural.visible
  const showWater = layerState.env_water.visible
  const showHillshade = layerState.terrain_hillshade.visible
  const showTerrain = layerState.terrain_3d.visible

  const geometry = useMemo(() => {
    const geo = new THREE.PlaneGeometry(ov.width_km, ov.height_km, ov.cols - 1, ov.rows - 1)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position
    const span = Math.max(1, ov.elev_max_m - ov.elev_min_m)
    const colors = new Float32Array(pos.count * 3)

    for (let i = 0; i < pos.count; i++) {
      const rIdx = Math.floor(i / ov.cols)
      const cIdx = i % ov.cols
      const e = ov.elevation[i] ?? ov.elev_min_m
      pos.setY(i, elevKmY(e, ov.elev_min_m))

      // Finite-difference slope for District Slope layer
      const eL = ov.elevation[rIdx * ov.cols + Math.max(0, cIdx - 1)] ?? e
      const eR = ov.elevation[rIdx * ov.cols + Math.min(ov.cols - 1, cIdx + 1)] ?? e
      const eU = ov.elevation[Math.max(0, rIdx - 1) * ov.cols + cIdx] ?? e
      const eD = ov.elevation[Math.min(ov.rows - 1, rIdx + 1) * ov.cols + cIdx] ?? e
      const dx = (eR - eL) / (2 * ov.tile_resolution_m)
      const dy = (eD - eU) / (2 * ov.tile_resolution_m)
      const slopeDeg = (Math.atan(Math.hypot(dx, dy)) * 180) / Math.PI

      const altT = (e - ov.elev_min_m) / span
      const [ar, ag, ab] = altitudeRGB(altT)
      const wc = ov.worldcover[i] ?? 10
      const [wr, wg, wb] = WC_RGB[wc] ?? [0.24, 0.34, 0.20]

      let r = ar
      let g = ag
      let b = ab

      if (showSlope) {
        const sT = Math.min(1, slopeDeg / 35)
        if (sT < 0.45) {
          ;[r, g, b] = lerpStop(sT, 0, 0.45, [0.12, 0.23, 0.37], [0.18, 0.55, 0.34])
        } else {
          ;[r, g, b] = lerpStop(sT, 0.45, 1, [0.92, 0.70, 0.03], [0.86, 0.15, 0.15])
        }
      } else if (showElev) {
        if (altT < 0.5) {
          ;[r, g, b] = lerpStop(altT, 0, 0.5, [0.11, 0.31, 0.24], [0.30, 0.54, 0.33])
        } else {
          ;[r, g, b] = lerpStop(altT, 0.5, 1, [0.78, 0.72, 0.43], [0.88, 0.84, 0.78])
        }
      } else if (showVegClass) {
        ;[r, g, b] = [wr, wg, wb]
      } else {
        const useWc =
          (wc === 10 && layerState.env_forest.visible) ||
          (wc === 30 && showGrass) ||
          (wc === 40 && showAg) ||
          (wc === 80 && showWater) ||
          (wc === 50 && layerState.infra_settlements.visible) ||
          wc === 20 ||
          wc === 60
        if (useWc) {
          const micro = (Math.sin(rIdx * 0.67 + cIdx * 1.13) * Math.cos(rIdx * 1.29 - cIdx * 0.59)) * 0.04
          r = ar * 0.36 + wr * 0.64 + micro
          g = ag * 0.36 + wg * 0.64 + micro * 0.85
          b = ab * 0.36 + wb * 0.64 + micro * 0.65
        }
        // Exposed granite cliff shading on steep Nilgiris ghats (>22 deg)
        if (slopeDeg > 22 && wc !== 80 && wc !== 50) {
          const rockMix = Math.min(0.62, (slopeDeg - 22) / 24)
          r = r * (1 - rockMix) + 0.38 * rockMix
          g = g * (1 - rockMix) + 0.35 * rockMix
          b = b * (1 - rockMix) + 0.32 * rockMix
        }
        // Directional hillshade & valley depth
        const sunShade = Math.max(0.76, Math.min(1.16, 0.96 - dx * 0.45 - dy * 0.35))
        const valleyAo = 0.84 + 0.16 * altT
        r *= sunShade * valleyAo
        g *= sunShade * valleyAo
        b *= sunShade * valleyAo
      }

      colors[i * 3] = r
      colors[i * 3 + 1] = g
      colors[i * 3 + 2] = b
    }
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    geo.computeVertexNormals()
    return geo
  }, [
    ov,
    showSlope,
    showElev,
    showVegClass,
    showGrass,
    showAg,
    showWater,
    layerState.env_forest.visible,
    layerState.infra_settlements.visible,
  ])

  useEffect(() => () => geometry.dispose(), [geometry])

  const handlePointerUp = (e: ThreeEvent<PointerEvent>) => {
    if (e.delta > 8) return
    e.stopPropagation()
    onTerrainClick(e.point.x, e.point.z)
  }

  return (
    <mesh geometry={geometry} visible={showTerrain} receiveShadow onPointerUp={handlePointerUp}>
      {showHillshade ? (
        <meshStandardMaterial vertexColors roughness={0.92} metalness={0.03} />
      ) : (
        <meshBasicMaterial vertexColors />
      )}
    </mesh>
  )
}

/** Progressive GPU-instanced trees shown only in Regional & Local views around camera focus. */
function RegionalInstancedForest({
  ov,
  visible,
  focusKm,
  scale,
}: {
  ov: DistrictOverviewData
  visible: boolean
  focusKm: [number, number]
  scale: ZoomScaleLevel
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null)
  const items = useMemo(() => {
    if (!visible || scale === 'district') return []
    const rng = mulberry32(9911)
    const radiusKm = scale === 'local' ? 6.5 : 14.0
    const step = scale === 'local' ? 1 : 2
    const out: Array<{ x: number; y: number; z: number; sc: number; col: THREE.Color }> = []
    const halfW = ov.width_km / 2
    const halfH = ov.height_km / 2

    for (let r = 0; r < ov.rows; r += step) {
      for (let c = 0; c < ov.cols; c += step) {
        const i = r * ov.cols + c
        if (ov.worldcover[i] !== 10) continue // only tree cover
        const xKm = (c / (ov.cols - 1)) * ov.width_km - halfW
        const zKm = (r / (ov.rows - 1)) * ov.height_km - halfH
        if (Math.hypot(xKm - focusKm[0], zKm - focusKm[1]) > radiusKm) continue

        const cnt = scale === 'local' ? 4 : 2
        for (let k = 0; k < cnt; k++) {
          const xx = xKm + (rng() - 0.5) * 0.45
          const zz = zKm + (rng() - 0.5) * 0.45
          const yy = elevKmY(sampleDistrictElev(ov, xx, zz), ov.elev_min_m)
          const sc = (scale === 'local' ? 0.14 : 0.22) * (0.8 + rng() * 0.45)
          const col = new THREE.Color().setHSL(0.34 + (rng() - 0.5) * 0.04, 0.48, 0.22 + rng() * 0.08)
          out.push({ x: xx, y: yy, z: zz, sc, col })
        }
      }
    }
    return out
  }, [ov, visible, focusKm, scale])

  useEffect(() => {
    const m = meshRef.current
    if (!m) return
    const dummy = new THREE.Object3D()
    items.forEach((it, idx) => {
      dummy.position.set(it.x, it.y + it.sc * 0.55, it.z)
      dummy.scale.set(it.sc, it.sc * 1.4, it.sc)
      dummy.updateMatrix()
      m.setMatrixAt(idx, dummy.matrix)
      m.setColorAt(idx, it.col)
    })
    m.count = items.length
    m.instanceMatrix.needsUpdate = true
    if (m.instanceColor) m.instanceColor.needsUpdate = true
  }, [items])

  if (!visible || scale === 'district' || items.length === 0) return null
  return (
    <instancedMesh ref={meshRef} args={[undefined, undefined, items.length]}>
      <coneGeometry args={[0.7, 1.0, 5]} />
      <meshStandardMaterial roughness={0.86} />
    </instancedMesh>
  )
}

/** Progressive GPU-instanced real OSM buildings in Local View (clickable!). */
function LocalBuildingsLayer({
  ov,
  localData,
  visible,
  onInspectBuilding,
}: {
  ov: DistrictOverviewData
  localData: LocalBuildingsResponse | null
  visible: boolean
  onInspectBuilding: (b: { id: string; classification: string; lat: number; lon: number; elevM: number }) => void
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null)
  const items = useMemo(() => {
    if (!visible || !localData?.buildings?.length) return []
    return localData.buildings.map((b, idx) => {
      const [x, z] = latLonToKm(ov, b.lat, b.lon)
      const elevM = Math.round(sampleDistrictElev(ov, x, z))
      const y = elevKmY(elevM, ov.elev_min_m)
      const lvls = Math.max(1, Math.min(4, Number(b.levels || 1) || 1))
      return { x, y, z, h: 0.04 * lvls, id: `BLDG-${idx + 1}`, classification: b.type || 'yes', lat: b.lat, lon: b.lon, elevM }
    })
  }, [ov, localData, visible])

  useEffect(() => {
    const m = meshRef.current
    if (!m) return
    const dummy = new THREE.Object3D()
    items.forEach((it, idx) => {
      dummy.position.set(it.x, it.y + it.h / 2, it.z)
      dummy.scale.set(0.06, it.h, 0.06)
      dummy.updateMatrix()
      m.setMatrixAt(idx, dummy.matrix)
    })
    m.count = items.length
    m.instanceMatrix.needsUpdate = true
  }, [items])

  if (!visible || items.length === 0) return null
  return (
    <instancedMesh
      ref={meshRef}
      args={[undefined, undefined, items.length]}
      onClick={(e) => {
        e.stopPropagation()
        if (e.instanceId !== undefined && items[e.instanceId]) {
          const b = items[e.instanceId]
          onInspectBuilding({
            id: b.id,
            classification: b.classification,
            lat: b.lat,
            lon: b.lon,
            elevM: b.elevM,
          })
        }
      }}
    >
      <boxGeometry args={[1, 1, 1]} />
      <meshStandardMaterial color="#e2e8f0" roughness={0.7} />
    </instancedMesh>
  )
}

/** Build a single merged THREE.LineSegments geometry from an array of polylines (1 draw call!). */
function buildMergedLineSegments(polylines: [number, number, number][][]): THREE.BufferGeometry | null {
  let segCount = 0
  for (const pl of polylines) {
    if (pl.length >= 2) segCount += pl.length - 1
  }
  if (segCount === 0) return null
  const pos = new Float32Array(segCount * 6)
  let ptr = 0
  for (const pl of polylines) {
    for (let i = 0; i < pl.length - 1; i++) {
      const a = pl[i]
      const b = pl[i + 1]
      pos[ptr++] = a[0]
      pos[ptr++] = a[1]
      pos[ptr++] = a[2]
      pos[ptr++] = b[0]
      pos[ptr++] = b[1]
      pos[ptr++] = b[2]
    }
  }
  const geo = new THREE.BufferGeometry()
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3))
  return geo
}

function MergedLineLayer({
  polylines,
  color,
  opacity = 0.8,
}: {
  polylines: [number, number, number][][]
  color: string
  opacity?: number
}) {
  const geo = useMemo(() => buildMergedLineSegments(polylines), [polylines])
  useEffect(() => () => geo?.dispose(), [geo])
  if (!geo) return null
  return (
    <lineSegments geometry={geo} raycast={() => null}>
      <lineBasicMaterial color={color} transparent opacity={opacity} />
    </lineSegments>
  )
}

/** Single InstancedMesh for all 305 accommodations (1 GPU draw call instead of 305!). */
function AccommodationsInstanced({
  ov,
  items,
  scale,
  selectedEntity,
  onSelect,
}: {
  ov: DistrictOverviewData
  items: DistrictAccommodation[]
  scale: ZoomScaleLevel
  selectedEntity: InspectedEntity | null
  onSelect: (entity: InspectedEntity) => void
}) {
  const meshRef = useRef<THREE.InstancedMesh | null>(null)
  const coords = useMemo(
    () =>
      items.map((a) => {
        const elevM = Math.round(sampleDistrictElev(ov, a.x_km, a.z_km))
        const y = elevKmY(elevM, ov.elev_min_m) + 0.24
        const colHex =
          a.kind === 'guest_house'
            ? '#ec4899'
            : a.kind === 'hostel'
              ? '#14b8a6'
              : a.kind === 'chalet'
                ? '#f472b6'
                : '#a855f7'
        return { a, elevM, y, color: new THREE.Color(colHex) }
      }),
    [ov, items],
  )

  useEffect(() => {
    const m = meshRef.current
    if (!m) return
    const dummy = new THREE.Object3D()
    const sz = scale === 'local' ? 0.16 : 0.25
    coords.forEach((c, idx) => {
      dummy.position.set(c.a.x_km, c.y, c.a.z_km)
      dummy.scale.setScalar(sz)
      dummy.updateMatrix()
      m.setMatrixAt(idx, dummy.matrix)
      m.setColorAt(idx, c.color)
    })
    m.count = coords.length
    m.instanceMatrix.needsUpdate = true
    if (m.instanceColor) m.instanceColor.needsUpdate = true
    m.computeBoundingSphere()
  }, [coords, scale])

  const selectedCoord =
    selectedEntity?.kind === 'accommodation'
      ? coords.find(
          (c) => c.a.name === selectedEntity.name && Math.abs(c.a.lat - selectedEntity.lat) < 1e-4,
        )
      : undefined

  return (
    <group>
      {coords.length > 0 && (
        <instancedMesh
          ref={meshRef}
          args={[undefined, undefined, coords.length]}
          frustumCulled={false}
          onClick={(e) => {
            e.stopPropagation()
            if (e.instanceId !== undefined && coords[e.instanceId]) {
              const c = coords[e.instanceId]
              onSelect({
                kind: 'accommodation',
                name: c.a.name,
                category: c.a.kind,
                lat: c.a.lat,
                lon: c.a.lon,
                elevM: c.elevM,
                xKm: c.a.x_km,
                zKm: c.a.z_km,
                osmId: c.a.osm_id,
                phone: c.a.phone,
                website: c.a.website,
                dataSource: c.a.source ?? 'OpenStreetMap',
              })
            }
          }}
        >
          <octahedronGeometry args={[1, 0]} />
          <meshStandardMaterial emissive="#4c1d95" emissiveIntensity={0.45} roughness={0.35} />
        </instancedMesh>
      )}
      {selectedCoord && (
        <group position={[selectedCoord.a.x_km, selectedCoord.y, selectedCoord.a.z_km]}>
          <mesh>
            <octahedronGeometry args={[0.38, 0]} />
            <meshStandardMaterial color="#ffffff" emissive="#a855f7" emissiveIntensity={2.0} />
          </mesh>
          <mesh position={[0, -0.1, 0]} rotation={[-Math.PI / 2, 0, 0]}>
            <ringGeometry args={[0.45, 0.62, 20]} />
            <meshBasicMaterial color="#ffffff" side={THREE.DoubleSide} />
          </mesh>
        </group>
      )}
    </group>
  )
}

/** 6.4 km x 6.4 km Simulation Area Boundary + 64x64 Grid Preview draped on the terrain. */
function SelectionBox64x64({
  ov,
  area,
}: {
  ov: DistrictOverviewData
  area: SelectedAreaInfo
}) {
  const half = 3.2 // 6.4 km / 2
  const { borderPts, gridLines } = useMemo(() => {
    const pt = (x: number, z: number): [number, number, number] => [
      x,
      elevKmY(sampleDistrictElev(ov, x, z), ov.elev_min_m) + 0.14,
      z,
    ]
    const b: [number, number, number][] = []
    for (let i = 0; i <= 16; i++) b.push(pt(area.xKm - half + (i / 16) * 6.4, area.zKm - half))
    for (let i = 0; i <= 16; i++) b.push(pt(area.xKm + half, area.zKm - half + (i / 16) * 6.4))
    for (let i = 0; i <= 16; i++) b.push(pt(area.xKm + half - (i / 16) * 6.4, area.zKm + half))
    for (let i = 0; i <= 16; i++) b.push(pt(area.xKm - half, area.zKm + half - (i / 16) * 6.4))

    // Draw 16x16 sub-grid lines representing 400 m intervals (64x64 cells @ 100 m inside)
    const lines: [number, number, number][][] = []
    for (let k = 1; k < 16; k++) {
      const off = -half + k * 0.4
      lines.push([pt(area.xKm + off, area.zKm - half), pt(area.xKm + off, area.zKm + half)])
      lines.push([pt(area.xKm - half, area.zKm + off), pt(area.xKm + half, area.zKm + off)])
    }
    return { borderPts: b, gridLines: lines }
  }, [ov, area])

  return (
    <group>
      <Line points={borderPts} color="#f97316" lineWidth={2.8} />
      {gridLines.map((pts, idx) => (
        <Line key={idx} points={pts} color="#fb923c" lineWidth={0.8} transparent opacity={0.45} />
      ))}
    </group>
  )
}

function DistrictCameraController({
  controlsRef,
  cameraCommand,
  onDistanceChange,
}: {
  controlsRef: React.RefObject<OrbitControlsImpl | null>
  cameraCommand: { preset: ZoomScaleLevel | 'reset' | 'focus'; nonce: number; focusKm?: [number, number] }
  onDistanceChange: (distKm: number, targetKm: [number, number]) => void
}) {
  const { camera } = useThree()
  const goalPos = useRef<THREE.Vector3 | null>(null)
  const goalTarget = useRef<THREE.Vector3 | null>(null)
  const lastReport = useRef(0)

  useEffect(() => {
    const fx = cameraCommand.focusKm?.[0] ?? 0
    const fz = cameraCommand.focusKm?.[1] ?? 0
    if (cameraCommand.preset === 'district' || cameraCommand.preset === 'reset') {
      goalPos.current = new THREE.Vector3(0, 62, 58)
      goalTarget.current = new THREE.Vector3(0, 3.0, 0)
    } else if (cameraCommand.preset === 'regional') {
      goalPos.current = new THREE.Vector3(fx + 14, 22, fz + 18)
      goalTarget.current = new THREE.Vector3(fx, 4.5, fz)
    } else if (cameraCommand.preset === 'local' || cameraCommand.preset === 'focus') {
      goalPos.current = new THREE.Vector3(fx + 4.5, 9.5, fz + 6.5)
      goalTarget.current = new THREE.Vector3(fx, 5.0, fz)
    }
  }, [cameraCommand])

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

  useFrame((state, delta) => {
    const ctrl = controlsRef.current
    if (!ctrl) return
    if (goalPos.current && goalTarget.current) {
      const alpha = 1 - Math.exp(-5.0 * Math.min(delta, 0.05))
      camera.position.lerp(goalPos.current, alpha)
      ctrl.target.lerp(goalTarget.current, alpha)
      ctrl.update()
      if (camera.position.distanceTo(goalPos.current) < 0.25) {
        goalPos.current = null
        goalTarget.current = null
      }
    }

    // Clamp camera strictly above terrain & prevent infinite zoom-out
    if (camera.position.y < 1.2) camera.position.y = 1.2

    const now = state.clock.elapsedTime
    if (now - lastReport.current > 0.25) {
      lastReport.current = now
      const d = camera.position.distanceTo(ctrl.target)
      onDistanceChange(d, [ctrl.target.x, ctrl.target.z])
    }
  })

  return null
}

export function DistrictExplorer3D({
  overview,
  layerState,
  selectAreaMode,
  selectedArea,
  selectedEntity,
  cameraCommand,
  onZoomScaleChange,
  onLocalLoadingChange,
  onSelectArea,
  onInspectEntity,
}: DistrictExplorer3DProps) {
  const controlsRef = useRef<OrbitControlsImpl | null>(null)
  const overlayRef = useRef<HTMLDivElement | null>(null)
  const [scale, setScale] = useState<ZoomScaleLevel>('district')
  const [focusKm, setFocusKm] = useState<[number, number]>([0, 0])
  const [localData, setLocalData] = useState<LocalBuildingsResponse | null>(null)
  const lastFetchedCenter = useRef<[number, number] | null>(null)

  const handleDistanceChange = useCallback(
    (distKm: number, targetKm: [number, number]) => {
      const nextScale: ZoomScaleLevel =
        distKm < 19 ? 'local' : distKm < 50 ? 'regional' : 'district'
      setScale(nextScale)
      setFocusKm(targetKm)
      onZoomScaleChange(nextScale, distKm)
    },
    [onZoomScaleChange],
  )

  // Progressive Local View loading (debounced 300 ms so smooth camera glides don't spam aborts)
  useEffect(() => {
    if (scale !== 'local') return
    const [lat, lon] = kmToLatLon(overview, focusKm[0], focusKm[1])
    if (
      lastFetchedCenter.current &&
      Math.hypot(lastFetchedCenter.current[0] - lat, lastFetchedCenter.current[1] - lon) < 0.015
    ) {
      return
    }
    const timer = window.setTimeout(() => {
      lastFetchedCenter.current = [lat, lon]
      onLocalLoadingChange?.(true)
      api
        .getLocalFeatures(lat, lon, 3600)
        .then(setLocalData)
        .catch(() => {})
        .finally(() => onLocalLoadingChange?.(false))
    }, 300)
    return () => window.clearTimeout(timer)
  }, [scale, focusKm, overview, onLocalLoadingChange])

  const handleTerrainClick = (xKm: number, zKm: number) => {
    const [lat, lon] = kmToLatLon(overview, xKm, zKm)
    const elevM = Math.round(sampleDistrictElev(overview, xKm, zKm))
    if (selectAreaMode) {
      onSelectArea({ centerLat: lat, centerLon: lon, xKm, zKm, elevM })
    } else {
      onInspectEntity({
        kind: 'terrain_cell',
        title: 'Nilgiris Terrain Point',
        lat,
        lon,
        elevationM: elevM,
        dataSource: 'Copernicus DEM GLO-30 (30 m)',
      })
    }
  }

  // Precompute 3D boundary rings draped on terrain
  const boundaryPolylines = useMemo(() => {
    return overview.boundary_rings_km.map((ring) =>
      ring.map(([x, z]) => [x, elevKmY(sampleDistrictElev(overview, x, z), overview.elev_min_m) + 0.12, z] as [number, number, number]),
    )
  }, [overview])

  // Roads separated by infrastructure category & LOD (merged into 3 LineSegments draw calls)
  const { trunkPolys, highwayPolys, localPolys } = useMemo(() => {
    const showNat = layerState.infra_national_hw.visible
    const showState = layerState.infra_state_hw.visible
    const showLoc = layerState.infra_local_roads.visible
    const trunk: [number, number, number][][] = []
    const highway: [number, number, number][][] = []
    const loc: [number, number, number][][] = []

    if (showNat || showState || showLoc) {
      for (const r of overview.roads) {
        const isTrunk = r.kind === 'trunk' || r.kind === 'trunk_link'
        const isState = r.kind === 'primary' || r.kind === 'secondary'
        const isLoc = r.kind === 'tertiary' || r.kind === 'tertiary_link'
        if (isTrunk && !showNat) continue
        if (isState && (!showState || (scale === 'district' && r.kind !== 'primary'))) continue
        if (isLoc && (!showLoc || scale === 'district')) continue
        if (!isTrunk && !isState && !isLoc) continue

        const pts = r.pts.map(
          ([x, z]) => [x, elevKmY(sampleDistrictElev(overview, x, z), overview.elev_min_m) + 0.08, z] as [number, number, number],
        )
        if (isTrunk) trunk.push(pts)
        else if (isState) highway.push(pts)
        else loc.push(pts)
      }
    }

    if (showLoc && scale === 'local' && localData?.local_roads) {
      for (const r of localData.local_roads) {
        loc.push(
          r.coords.map(([lat, lon]) => {
            const [x, z] = latLonToKm(overview, lat, lon)
            return [x, elevKmY(sampleDistrictElev(overview, x, z), overview.elev_min_m) + 0.09, z] as [number, number, number]
          }),
        )
      }
    }
    return { trunkPolys: trunk, highwayPolys: highway, localPolys: loc }
  }, [
    overview,
    layerState.infra_national_hw.visible,
    layerState.infra_state_hw.visible,
    layerState.infra_local_roads.visible,
    scale,
    localData,
  ])

  // Water bodies / rivers
  const visibleWater = useMemo(() => {
    if (!layerState.env_water.visible) return []
    const allowed = scale === 'district' ? new Set(['river', 'water']) : new Set(['river', 'stream', 'water'])
    return overview.water
      .filter((w) => allowed.has(w.kind))
      .slice(0, scale === 'district' ? 120 : 350)
      .map((w) =>
        w.pts.map(([x, z]) => [x, elevKmY(sampleDistrictElev(overview, x, z), overview.elev_min_m) + 0.06, z] as [number, number, number]),
      )
  }, [overview, layerState.env_water.visible, scale])

  // LOD-filtered towns & peaks
  const visiblePlaces = useMemo(() => {
    if (!layerState.infra_settlements.visible) return []
    return scale === 'district'
      ? overview.places.filter((p) => p.kind === 'town' || p.kind === 'city' || p.kind === 'peak').slice(0, 18)
      : overview.places.slice(0, scale === 'regional' ? 45 : 90)
  }, [overview.places, layerState.infra_settlements.visible, scale])

  // Category-filtered accommodations (Hotels, Guest Houses, Hostels/Homestays, Chalets)
  const visibleAccom = useMemo(() => {
    const allowedKinds = new Set<string>()
    if (layerState.accom_hotels.visible) allowedKinds.add('hotel')
    if (layerState.accom_guest_houses.visible) allowedKinds.add('guest_house')
    if (layerState.accom_homestays.visible) allowedKinds.add('hostel')
    if (layerState.accom_chalets.visible) allowedKinds.add('chalet')
    if (allowedKinds.size === 0) return []
    const filtered = overview.accommodations.filter((a) => allowedKinds.has(a.kind))
    if (scale === 'district') return filtered.slice(0, 40)
    if (scale === 'regional') return filtered.slice(0, 140)
    return filtered
  }, [
    overview.accommodations,
    layerState.accom_hotels.visible,
    layerState.accom_guest_houses.visible,
    layerState.accom_homestays.visible,
    layerState.accom_chalets.visible,
    scale,
  ])

  return (
    <div
      className={`relative w-full h-full rounded-lg border border-line overflow-hidden bg-[#0a1017] ${
        selectAreaMode ? 'cursor-crosshair' : ''
      }`}
    >
      <Canvas
        shadows="percentage"
        dpr={[1, 2]}
        camera={{ position: [0, 62, 58], fov: 42, near: 0.2, far: 400 }}
        gl={{
          antialias: true,
          powerPreference: 'high-performance',
          toneMapping: THREE.ACESFilmicToneMapping,
          toneMappingExposure: 1.06,
        }}
      >
        <color attach="background" args={['#101924']} />
        <fog attach="fog" args={['#101924', 120, 265]} />

        <hemisphereLight args={['#b8d6f4', '#263122', 0.88]} />
        <directionalLight
          position={[55, 75, 45]}
          intensity={1.95}
          color="#fff1dc"
          castShadow
          shadow-mapSize={[2048, 2048]}
          shadow-camera-left={-55}
          shadow-camera-right={55}
          shadow-camera-top={55}
          shadow-camera-bottom={-55}
          shadow-camera-near={10}
          shadow-camera-far={180}
          shadow-bias={-0.0005}
        />
        <directionalLight position={[-45, 30, -40]} intensity={0.45} color="#7ea8d8" />

        <DistrictTerrain ov={overview} layerState={layerState} onTerrainClick={handleTerrainClick} />

        {/* Real Nilgiris District Administrative Boundary */}
        {boundaryPolylines.map((pts, idx) => (
          <Line key={idx} points={pts} color="#22c55e" lineWidth={2.2} transparent opacity={0.9} />
        ))}

        {/* Merged Roads & Rivers (4 GPU draw calls total instead of 1,400+!) */}
        <MergedLineLayer polylines={trunkPolys} color="#f59e0b" opacity={0.85} />
        <MergedLineLayer polylines={highwayPolys} color="#cbd5e1" opacity={0.72} />
        <MergedLineLayer polylines={localPolys} color="#94a3b8" opacity={0.65} />
        <MergedLineLayer polylines={visibleWater} color="#38bdf8" opacity={0.75} />

        {/* Progressive Instanced Trees (Regional & Local LOD) */}
        <RegionalInstancedForest ov={overview} visible={layerState.env_forest.visible} focusKm={focusKm} scale={scale} />

        {/* Progressive Real OSM Buildings (Local LOD) */}
        <LocalBuildingsLayer
          ov={overview}
          localData={localData}
          visible={layerState.infra_buildings.visible && scale === 'local'}
          onInspectBuilding={(b) =>
            onInspectEntity({
              kind: 'building',
              buildingId: b.id,
              classification: b.classification,
              lat: b.lat,
              lon: b.lon,
              elevM: b.elevM,
              dataSource: 'OpenStreetMap (Local LOD)',
            })
          }
        />

        {/* Towns, Settlements & Peaks */}
        {visiblePlaces.map((p: DistrictPlace, idx: number) => {
          const y = elevKmY(sampleDistrictElev(overview, p.x_km, p.z_km), overview.elev_min_m)
          const isPeak = p.kind === 'peak'
          return (
            <group
              key={`${p.name}-${idx}`}
              position={[p.x_km, y, p.z_km]}
              onClick={(e) => {
                e.stopPropagation()
                onInspectEntity({
                  kind: 'place',
                  name: p.name,
                  category: p.kind,
                  lat: p.lat,
                  lon: p.lon,
                  elevM: Math.round(sampleDistrictElev(overview, p.x_km, p.z_km)),
                  xKm: p.x_km,
                  zKm: p.z_km,
                  dataSource: 'OpenStreetMap',
                })
              }}
            >
              <mesh position={[0, 0.2, 0]}>
                <sphereGeometry args={[isPeak ? 0.24 : 0.3, 8, 8]} />
                <meshBasicMaterial color={isPeak ? '#fbbf24' : '#f8fafc'} />
              </mesh>
              {(scale !== 'district' || p.kind === 'town' || p.kind === 'city' || idx < 6) && (
                <Html portal={overlayRef as unknown as React.RefObject<HTMLElement>} position={[0, 0.55, 0]} center zIndexRange={[10, 0]}>
                  <div className="pointer-events-none px-1.5 py-0.5 rounded bg-[#0e1114]/82 border border-line/70 text-[10px] text-ink whitespace-nowrap">
                    {isPeak ? '▲ ' : ''}{p.name}
                  </div>
                </Html>
              )}
            </group>
          )
        })}

        {/* Instanced Hotels, Guest Houses, Homestays, Chalets (1 draw call!) */}
        <AccommodationsInstanced
          ov={overview}
          items={visibleAccom}
          scale={scale}
          selectedEntity={selectedEntity}
          onSelect={onInspectEntity}
        />

        {/* 6.4 km x 6.4 km Selection Preview */}
        {selectedArea && <SelectionBox64x64 ov={overview} area={selectedArea} />}

        <OrbitControls
          ref={controlsRef}
          makeDefault
          enableDamping
          dampingFactor={0.08}
          minDistance={3.5}
          maxDistance={125}
          maxPolarAngle={Math.PI * 0.46}
        />
        <DistrictCameraController
          controlsRef={controlsRef}
          cameraCommand={cameraCommand}
          onDistanceChange={handleDistanceChange}
        />
      </Canvas>

      {/* Portal container for crisp Html place labels */}
      <div ref={overlayRef} className="pointer-events-none absolute inset-0 overflow-hidden" />

      {/* North Indicator & Geographical Scale HUD */}
      <div className="pointer-events-none absolute top-3 left-3 px-2.5 py-1.5 rounded bg-[#0e1114]/86 border border-line/80 text-[11px] text-ink backdrop-blur-xs">
        <div className="font-semibold text-emerald-300">
          {overview.district_name} District · Multi-Scale Twin ({overview.width_km} × {overview.height_km} km)
        </div>
        <div className="text-[10px] text-muted tabular-nums">
          LOD: <span className="uppercase text-sky-300 font-semibold">{scale}</span> · Real OSM + Copernicus DEM ({overview.elev_min_m}–{overview.elev_max_m} m)
        </div>
      </div>

      <div className="pointer-events-none absolute top-3 right-3 px-2.5 py-1.5 rounded bg-[#0e1114]/86 border border-line/80 text-center">
        <div className="text-[11px] font-bold text-amber-300 leading-none">▲ N</div>
        <div className="text-[9px] text-muted mt-0.5">EPSG:32643</div>
      </div>

      <div className="pointer-events-none absolute bottom-3 left-3 px-2.5 py-1 rounded bg-[#0e1114]/82 border border-line/80 text-[10px] text-muted flex items-center gap-3">
        <span>Scale: 10 km bar</span>
        <span className="inline-block w-14 h-0.5 bg-ink" />
        <span>
          {selectAreaMode
            ? 'Click anywhere in Nilgiris to place 6.4 × 6.4 km (64×64) simulation box'
            : 'Click any town, road, building, accommodation, or terrain point to inspect'}
        </span>
      </div>

      {/* Dynamic Legend for all enabled layers */}
      <div className="absolute bottom-3 right-3">
        <DynamicLegend
          layerState={layerState}
          allowedIds={[
            'terrain_3d',
            'terrain_elevation',
            'terrain_slope',
            'env_forest',
            'env_veg_class',
            'env_water',
            'infra_national_hw',
            'accom_hotels',
          ]}
        />
      </div>
    </div>
  )
}
