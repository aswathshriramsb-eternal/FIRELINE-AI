import { useEffect, useMemo } from 'react'
import * as THREE from 'three'
import type { PredictionPayload, StaticForestData } from '../../types'
import { cellToXZ, elevToY, getMinMaxElev, GRID_N, sampleHeight } from './geo'

export interface PredictionLayersConfig {
  showIgnitionRisk: boolean
  showForecastExposure: boolean
  showUncertainty: boolean
  showVulnerableAssets: boolean
  riskOpacity?: number
  spreadOpacity?: number
}

interface PredictionOverlay3DProps {
  staticData: StaticForestData
  prediction: PredictionPayload | null
  config: PredictionLayersConfig
}

function buildOverlayMeshGeo(
  elev: number[],
  minElev: number,
  offsetY: number,
): THREE.PlaneGeometry {
  const geo = new THREE.PlaneGeometry(GRID_N - 1, GRID_N - 1, GRID_N - 1, GRID_N - 1)
  geo.rotateX(-Math.PI / 2)
  const pos = geo.attributes.position
  for (let i = 0; i < pos.count; i++) {
    pos.setY(i, elevToY(elev[i], minElev) + offsetY)
  }
  const colors = new Float32Array(pos.count * 4)
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 4))
  return geo
}

/**
 * Distinct 3D Prediction Visualisation Layers (never styled like actual orange/red fire!):
 * - Ignition Risk: magenta/violet heatmap on eligible unburned cells only
 * - Predicted Fire Exposure: translucent cyan-blue forecast zone draped above terrain
 * - Forecast Uncertainty: slate-to-amber variance overlay
 * - Vulnerable Assets: elevated diamond beacons colour-coded by ranked threat level
 */
export function PredictionOverlay3D({
  staticData,
  prediction,
  config,
}: PredictionOverlay3DProps) {
  const { min: minElev } = useMemo(
    () => getMinMaxElev(staticData.elevation),
    [staticData.elevation],
  )

  const heatmapGeo = useMemo(
    () => buildOverlayMeshGeo(staticData.elevation, minElev, 0.11),
    [staticData.elevation, minElev],
  )

  // Fill RGBA vertex colours cleanly whenever prediction or toggle changes
  useEffect(() => {
    const colAttr = heatmapGeo.attributes.color as THREE.BufferAttribute
    const arr = colAttr.array as Float32Array
    const anyRaster =
      config.showIgnitionRisk || config.showForecastExposure || config.showUncertainty

    if (!prediction || !anyRaster) {
      arr.fill(0)
      colAttr.needsUpdate = true
      return
    }

    const riskOp = config.riskOpacity ?? 1
    const spreadOp = config.spreadOpacity ?? 1

    for (let i = 0; i < colAttr.count; i++) {
      let r = 0
      let g = 0
      let b = 0
      let a = 0

      if (config.showIgnitionRisk && prediction.ignition_excluded[i] === 0) {
        const v = prediction.ignition_risk[i]
        if (v > 0.22) {
          const t = Math.min(1, (v - 0.22) / 0.78)
          r = 0.52 + 0.44 * t
          g = 0.16 + 0.12 * (1 - t)
          b = 0.88 - 0.24 * t
          a = Math.max(a, (0.18 + 0.46 * t) * riskOp)
        }
      }

      if (config.showForecastExposure) {
        const p = prediction.forecast_exposure[i]
        if (p > 0.12) {
          const t = Math.min(1, (p - 0.12) / 0.88)
          // Distinct cool CYAN-BLUE forecast styling (never confused with actual orange/red fire!)
          const cr = 0.08 + 0.25 * t
          const cg = 0.72 + 0.22 * t
          const cb = 0.98
          const ca = (0.28 + 0.50 * t) * spreadOp
          const w = ca / (a + ca || 1)
          r = r * (1 - w) + cr * w
          g = g * (1 - w) + cg * w
          b = b * (1 - w) + cb * w
          a = Math.max(a, ca)
        }
      }

      if (config.showUncertainty) {
        const u = prediction.forecast_uncertainty[i]
        if (u > 0.2) {
          // Bright amber-teal variance highlight showing ensemble disagreement
          const t = Math.min(1, (u - 0.2) / 0.8)
          const ur = 0.96
          const ug = 0.82 - 0.28 * t
          const ub = 0.18
          const ua = 0.25 + 0.52 * t
          const w = ua / (a + ua || 1)
          r = r * (1 - w) + ur * w
          g = g * (1 - w) + ug * w
          b = b * (1 - w) + ub * w
          a = Math.max(a, ua)
        }
      }

      arr[i * 4] = r
      arr[i * 4 + 1] = g
      arr[i * 4 + 2] = b
      arr[i * 4 + 3] = a
    }
    colAttr.needsUpdate = true
  }, [heatmapGeo, prediction, config])

  useEffect(() => () => heatmapGeo.dispose(), [heatmapGeo])

  const threatColor = (level: string): string => {
    if (level === 'critical') return '#f43f5e'
    if (level === 'high') return '#f97316'
    if (level === 'moderate') return '#eab308'
    return '#38bdf8'
  }

  return (
    <group>
      {/* Draped prediction raster overlay (non-blocking for terrain raycasts) */}
      {(config.showIgnitionRisk || config.showForecastExposure || config.showUncertainty) && (
        <mesh geometry={heatmapGeo} raycast={() => null} renderOrder={2}>
          <meshBasicMaterial
            vertexColors
            transparent
            depthWrite={false}
            side={THREE.DoubleSide}
          />
        </mesh>
      )}

      {/* Vulnerable Asset 3D Beacons (top 12 ranked regions to keep 3D view uncluttered) */}
      {config.showVulnerableAssets &&
        prediction &&
        prediction.vulnerable_regions.slice(0, 12).map((reg) => {
          const [ry, rx] = reg.centroid
          const [wx, wz] = cellToXZ(ry, rx)
          const gy = sampleHeight(staticData.elevation, minElev, ry, rx)
          const col = threatColor(reg.threat_level)
          const h = reg.threat_level === 'critical' ? 3.8 : reg.threat_level === 'high' ? 3.2 : 2.5
          return (
            <group key={reg.region_id} position={[wx, gy, wz]}>
              {/* Vertical beacon stem */}
              <mesh position={[0, h / 2, 0]}>
                <cylinderGeometry args={[0.06, 0.08, h, 6]} />
                <meshBasicMaterial color={col} transparent opacity={0.75} />
              </mesh>
              {/* Floating diamond */}
              <mesh position={[0, h + 0.38, 0]}>
                <octahedronGeometry args={[0.52, 0]} />
                <meshStandardMaterial
                  color={col}
                  emissive={col}
                  emissiveIntensity={reg.threat_level === 'critical' ? 1.8 : 0.9}
                  roughness={0.3}
                />
              </mesh>
              {/* Base ground halo */}
              <mesh position={[0, 0.14, 0]} rotation={[-Math.PI / 2, 0, 0]}>
                <ringGeometry args={[0.9, 1.18, 20]} />
                <meshBasicMaterial color={col} transparent opacity={0.68} side={THREE.DoubleSide} />
              </mesh>
            </group>
          )
        })}
    </group>
  )
}
