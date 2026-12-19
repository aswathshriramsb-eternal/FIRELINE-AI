import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import type { ThreeEvent } from '@react-three/fiber'
import type { SimulationState, StaticForestData } from '../../types'
import { sampleEnvLayerRGB, type EnvGrid, type EnvLayerId } from '../../env'
import { altitudeRGB, cellToXZ, elevToY, getMinMaxElev, GRID_N, HALF, sampleHeight, worldToCell } from './geo'

export type TerrainOverlay3D = EnvLayerId

interface TerrainMeshProps {
  staticData: StaticForestData
  simState: SimulationState
  envGrid: EnvGrid
  elevationTint: boolean
  surfaceLayer: TerrainOverlay3D
  showRiskOverlay: boolean
  selectedCell: [number, number] | null
  onCellClick?: (row: number, col: number) => void
}

const VEG_GROUND_RGB: Record<number, [number, number, number]> = {
  0: [0.13, 0.25, 0.36], // water / barren slate
  1: [0.41, 0.49, 0.22], // grassland
  2: [0.24, 0.38, 0.19], // shrubland
  3: [0.14, 0.30, 0.15], // mixed forest floor
  4: [0.09, 0.22, 0.12], // dense shola forest floor
  5: [0.47, 0.44, 0.39], // settlement pad
}

function cellMicroNoise(row: number, col: number): number {
  const n1 = Math.sin(row * 0.73 + col * 1.17) * Math.cos(row * 1.31 - col * 0.61)
  const n2 = Math.sin(row * 2.41 + col * 1.89) * 0.45
  return Math.max(-1, Math.min(1, (n1 + n2) * 0.7))
}

export function TerrainMesh({
  staticData,
  simState,
  envGrid,
  elevationTint,
  surfaceLayer,
  showRiskOverlay,
  selectedCell,
  onCellClick,
}: TerrainMeshProps) {
  const { min: minElev, max: maxElev } = useMemo(
    () => getMinMaxElev(staticData.elevation),
    [staticData.elevation],
  )
  const elevSpan = Math.max(1, maxElev - minElev)

  // Geometry built once from elevation data
  const geometry = useMemo(() => {
    const geo = new THREE.PlaneGeometry(GRID_N - 1, GRID_N - 1, GRID_N - 1, GRID_N - 1)
    geo.rotateX(-Math.PI / 2)
    const pos = geo.attributes.position
    for (let i = 0; i < pos.count; i++) {
      pos.setY(i, elevToY(staticData.elevation[i], minElev))
    }
    const colors = new Float32Array(pos.count * 3)
    geo.setAttribute('color', new THREE.BufferAttribute(colors, 3))
    geo.computeVertexNormals()
    return geo
  }, [staticData.elevation, minElev])

  // Fast dynamic vertex colour update whenever simulation state, environmental layer, or risk toggle changes
  useEffect(() => {
    const colorAttr = geometry.attributes.color as THREE.BufferAttribute
    const arr = colorAttr.array as Float32Array
    const st = simState.fire_state
    const inten = simState.fire_intensity
    const hasFire = simState.metrics.burning_cells > 0

    for (let i = 0; i < colorAttr.count; i++) {
      const elevM = staticData.elevation[i]
      const altT = (elevM - minElev) / elevSpan
      const [ar, ag, ab] = altitudeRGB(altT)
      const vt = staticData.veg_type[i]
      const [vr, vg, vb] = VEG_GROUND_RGB[vt] ?? [0.18, 0.30, 0.18]

      let r = 0
      let g = 0
      let b = 0

      if (surfaceLayer !== 'terrain') {
        ;[r, g, b] = sampleEnvLayerRGB(envGrid, surfaceLayer, i)
      } else {
        const rIdx = Math.floor(i / GRID_N)
        const cIdx = i % GRID_N
        const micro = cellMicroNoise(rIdx, cIdx) * 0.045

        r = (elevationTint ? ar * 0.62 + vr * 0.38 : vr * 0.72 + ar * 0.28) + micro
        g = (elevationTint ? ag * 0.62 + vg * 0.38 : vg * 0.72 + ag * 0.28) + micro * 0.85
        b = (elevationTint ? ab * 0.62 + vb * 0.38 : vb * 0.72 + ab * 0.28) + micro * 0.65

        // Exposed granite/basalt rock faces on steep Nilgiris ghat slopes (>20 deg)
        const slopeDeg = staticData.slope[i]
        if (slopeDeg > 20 && vt !== 0 && vt !== 5) {
          const rockMix = Math.min(0.68, (slopeDeg - 20) / 22)
          r = r * (1 - rockMix) + 0.39 * rockMix
          g = g * (1 - rockMix) + 0.36 * rockMix
          b = b * (1 - rockMix) + 0.33 * rockMix
        }

        // Valley ambient occlusion + subtle sun-aspect warmth
        const valleyAo = 0.84 + 0.16 * altT
        const slopeShade = 1 - Math.min(1, slopeDeg / 28) * 0.15
        const shade = valleyAo * slopeShade
        r *= shade
        g *= shade
        b *= shade

        if (staticData.dist_road_m[i] <= 60 && vt !== 5) {
          r = r * 0.35 + 0.45 * 0.65
          g = g * 0.35 + 0.42 * 0.65
          b = b * 0.35 + 0.37 * 0.65
        }
      }

      // Purple AI predicted high-risk zones overlaid directly on unburned 3D terrain
      if (showRiskOverlay && st[i] === 0 && vt > 0) {
        const risk = hasFire
          ? Math.max(simState.spread_risk[i] * 0.92, simState.priority_risk[i])
          : staticData.ignition_risk[i] * 0.65 + staticData.vulnerability[i] * 0.35
        if (risk > 0.30) {
          const alpha = Math.min(0.68, (risk - 0.30) * 0.98)
          r = r * (1 - alpha) + 0.66 * alpha
          g = g * (1 - alpha) + 0.30 * alpha
          b = b * (1 - alpha) + 0.96 * alpha
        }
      }

      // Live fire state surface response
      const fs = st[i]
      if (fs === 1) {
        // Scorched glowing ground underneath active fire
        const fi = Math.max(0.2, Math.min(1.0, inten[i] || 0.5))
        r = 0.85 + 0.15 * fi
        g = fi > 0.6 ? 0.16 : 0.36
        b = 0.05
      } else if (fs === 2) {
        // Dark grey / charred burned scar
        r = 0.11 + altT * 0.04
        g = 0.11 + altT * 0.03
        b = 0.12 + altT * 0.03
      } else if (fs === 3) {
        // Cleared tan firebreak line
        r = 0.72
        g = 0.60
        b = 0.36
      }

      arr[i * 3] = Math.min(1, Math.max(0, r))
      arr[i * 3 + 1] = Math.min(1, Math.max(0, g))
      arr[i * 3 + 2] = Math.min(1, Math.max(0, b))
    }

    colorAttr.needsUpdate = true
  }, [
    geometry,
    staticData,
    simState.fire_state,
    simState.fire_intensity,
    simState.fuel_availability,
    simState.moisture,
    simState.wind_exposure,
    simState.spread_risk,
    simState.priority_risk,
    simState.metrics.burning_cells,
    elevationTint,
    envGrid,
    surfaceLayer,
    showRiskOverlay,
    minElev,
    elevSpan,
  ])

  // Solid cutaway earth pedestal skirt around all 4 edges
  const skirtGeo = useMemo(() => {
    const baseDepth = -2.2
    const positions: number[] = []
    const pushQuad = (
      x0: number, y0: number, z0: number,
      x1: number, y1: number, z1: number,
    ) => {
      positions.push(
        x0, y0, z0, x0, baseDepth, z0, x1, y1, z1,
        x1, y1, z1, x0, baseDepth, z0, x1, baseDepth, z1,
      )
    }

    const h = (r: number, c: number) => elevToY(staticData.elevation[r * GRID_N + c], minElev)

    for (let i = 0; i < GRID_N - 1; i++) {
      pushQuad(i + 1 - HALF, h(0, i + 1), -HALF, i - HALF, h(0, i), -HALF)
      pushQuad(i - HALF, h(GRID_N - 1, i), HALF, i + 1 - HALF, h(GRID_N - 1, i + 1), HALF)
      pushQuad(-HALF, h(i, 0), i - HALF, -HALF, h(i + 1, 0), i + 1 - HALF)
      pushQuad(HALF, h(i + 1, GRID_N - 1), i + 1 - HALF, HALF, h(i, GRID_N - 1), i - HALF)
    }

    const geo = new THREE.BufferGeometry()
    geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3))
    geo.computeVertexNormals()
    return geo
  }, [staticData.elevation, minElev])

  useEffect(() => () => geometry.dispose(), [geometry])
  useEffect(() => () => skirtGeo.dispose(), [skirtGeo])

  const handleClick = (e: ThreeEvent<MouseEvent>) => {
    if (!onCellClick) return
    e.stopPropagation()
    const [row, col] = worldToCell(e.point.x, e.point.z)
    onCellClick(row, col)
  }

  const selPos = useMemo<[number, number, number] | null>(() => {
    if (!selectedCell) return null
    const [r, c] = selectedCell
    const [x, z] = cellToXZ(r, c)
    const y = sampleHeight(staticData.elevation, minElev, r, c) + 0.14
    return [x, y, z]
  }, [selectedCell, staticData.elevation, minElev])

  return (
    <group>
      <mesh geometry={geometry} receiveShadow castShadow onClick={handleClick}>
        <meshStandardMaterial vertexColors roughness={0.91} metalness={0.04} />
      </mesh>

      <mesh geometry={skirtGeo}>
        <meshStandardMaterial color="#1d1916" roughness={0.96} metalness={0.02} side={THREE.DoubleSide} />
      </mesh>

      <mesh position={[0, -2.2, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <planeGeometry args={[GRID_N - 1, GRID_N - 1]} />
        <meshStandardMaterial color="#101317" roughness={1} />
      </mesh>

      {/* Selected cell cursor ring */}
      {selPos && (
        <mesh position={selPos} rotation={[-Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.52, 0.72, 20]} />
          <meshBasicMaterial color="#f8fafc" side={THREE.DoubleSide} />
        </mesh>
      )}
    </group>
  )
}
