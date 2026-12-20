import { useEffect, useMemo, useRef, useState } from 'react'
import type { FireUnit, MapLayer, SimulationState, StaticForestData } from '../types'

interface ForestCanvasProps {
  staticData: StaticForestData
  simState: SimulationState
  layer: MapLayer
  showRiskOverlay: boolean
  showVectors: boolean
  clickMode: 'inspect' | 'ignite'
  selectedCell: [number, number] | null
  onCellClick: (y: number, x: number) => void
  onCellHover?: (y: number, x: number) => void
}

const VEG_RGB: Record<number, [number, number, number]> = {
  0: [24, 42, 58],   // non-flammable water / bare rock
  1: [86, 126, 68],  // grassland
  2: [54, 102, 58],  // shrubland
  3: [34, 82, 48],   // mixed forest
  4: [20, 62, 38],   // dense forest
  5: [64, 78, 96],   // built-up / settlement (quiet tactical slate)
}

function lerp(a: number, b: number, t: number): number {
  return a + (b - a) * t
}

function rampColor(
  v: number,
  lo: number,
  hi: number,
  c0: [number, number, number],
  c1: [number, number, number],
): [number, number, number] {
  const t = hi <= lo ? 0 : Math.max(0, Math.min(1, (v - lo) / (hi - lo)))
  return [lerp(c0[0], c1[0], t), lerp(c0[1], c1[1], t), lerp(c0[2], c1[2], t)]
}

function computeShade(elev: number[], n: number): Float32Array {
  const shade = new Float32Array(n * n)
  for (let y = 0; y < n; y++) {
    for (let x = 0; x < n; x++) {
      const e = (yy: number, xx: number) =>
        elev[Math.min(n - 1, Math.max(0, yy)) * n + Math.min(n - 1, Math.max(0, xx))]
      const dzdx = (e(y, x + 1) - e(y, x - 1)) / 200.0
      const dzdy = (e(y + 1, x) - e(y - 1, x)) / 200.0
      // NW solar hillshade illumination
      const lit = 1.0 + (-dzdx * 0.7 - dzdy * 0.7) * 0.85
      shade[y * n + x] = Math.min(1.28, Math.max(0.72, lit))
    }
  }
  return shade
}

export function ForestCanvas({
  staticData,
  simState,
  layer,
  showRiskOverlay,
  showVectors,
  clickMode,
  selectedCell,
  onCellClick,
}: ForestCanvasProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const shadeRef = useRef<Float32Array | null>(null)
  const animUnitsRef = useRef<Map<number, { y: number; x: number }>>(new Map())
  const targetUnitsRef = useRef<FireUnit[]>([])
  const stateRef = useRef(simState)
  const hoverCellRef = useRef<[number, number] | null>(null)
  const selectedCellRef = useRef<[number, number] | null>(selectedCell)
  const [hoverCell, setHoverCell] = useState<[number, number] | null>(null)

  const n = staticData.grid_size

  const [elevMin, elevMax] = useMemo(() => {
    let lo = Infinity
    let hi = -Infinity
    for (const v of staticData.elevation) {
      if (v < lo) lo = v
      if (v > hi) hi = v
    }
    return [Number.isFinite(lo) ? lo : 0, Number.isFinite(hi) && hi > lo ? hi : lo + 1]
  }, [staticData.elevation])

  useEffect(() => {
    shadeRef.current = computeShade(staticData.elevation, n)
  }, [staticData.elevation, n])

  useEffect(() => {
    selectedCellRef.current = selectedCell
  }, [selectedCell])

  useEffect(() => {
    stateRef.current = simState
    targetUnitsRef.current = simState.units
    const anim = animUnitsRef.current
    for (const u of simState.units) {
      if (!anim.has(u.id)) {
        anim.set(u.id, { y: u.y, x: u.x })
      }
    }
  }, [simState])

  // Smooth 60fps animation loop (units & flame pulse) without rebinding on hover
  useEffect(() => {
    let raf = 0
    const render = (now: number) => {
      const cv = canvasRef.current
      if (!cv) {
        raf = requestAnimationFrame(render)
        return
      }
      const ctx = cv.getContext('2d')
      if (!ctx) return

      const st = stateRef.current
      const shade = shadeRef.current
      const W = cv.width
      const k = W / n
      const pulse = 0.5 + 0.5 * Math.sin(now * 0.007)

      const anim = animUnitsRef.current
      for (const u of targetUnitsRef.current) {
        const cur = anim.get(u.id) ?? { y: u.y, x: u.x }
        const dist = Math.hypot(u.y - cur.y, u.x - cur.x)
        if (dist > 14) {
          cur.y = u.y
          cur.x = u.x
        } else {
          cur.y += (u.y - cur.y) * 0.24
          cur.x += (u.x - cur.x) * 0.24
        }
        anim.set(u.id, cur)
      }

      // 1. Base 64x64 geospatial raster pass
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const i = y * n + x
          const sh = shade ? shade[i] : 1
          const fireState = st.fire_state[i]
          const intensity = st.fire_intensity[i]

          let r = 30
          let g = 80
          let b = 45

          if (layer === 'forest') {
            const c = VEG_RGB[staticData.veg_type[i]] ?? [34, 82, 48]
            r = c[0] * sh
            g = c[1] * sh
            b = c[2] * sh
            // Subtle road network corridor
            if (staticData.dist_road_m[i] <= 55 && staticData.veg_type[i] !== 5) {
              r = lerp(r, 110, 0.45)
              g = lerp(g, 118, 0.45)
              b = lerp(b, 130, 0.45)
            }
          } else if (layer === 'elevation') {
            ;[r, g, b] = rampColor(staticData.elevation[i], elevMin, elevMax, [22, 44, 68], [224, 198, 148])
            r *= 0.85 + 0.3 * (sh - 0.85)
            g *= 0.85 + 0.3 * (sh - 0.85)
            b *= 0.85 + 0.3 * (sh - 0.85)
          } else if (layer === 'fuel') {
            ;[r, g, b] = rampColor(st.fuel_availability[i], 0, 1.0, [18, 28, 38], [233, 172, 69])
          } else if (layer === 'moisture') {
            ;[r, g, b] = rampColor(st.moisture[i], 4, 32, [196, 94, 44], [32, 175, 212])
          } else if (layer === 'wind_exposure') {
            ;[r, g, b] = rampColor(st.wind_exposure[i], 0.55, 1.4, [36, 107, 206], [244, 119, 56])
          } else if (layer === 'ai_risk') {
            const v = Math.max(staticData.ignition_risk[i], st.priority_risk[i])
            ;[r, g, b] = rampColor(v, 0.15, 0.95, [17, 24, 39], [150, 117, 232])
          } else if (layer === 'spread_risk') {
            ;[r, g, b] = rampColor(st.spread_risk[i], 0, 1, [17, 24, 39], [32, 197, 232])
          } else if (layer === 'vulnerability') {
            ;[r, g, b] = rampColor(staticData.vulnerability[i], 0, 1, [17, 24, 39], [244, 119, 56])
          }

          // Restrained AI high-risk overlay (>= 0.55 threshold so terrain stays readable)
          if (showRiskOverlay && fireState === 0 && layer !== 'ai_risk') {
            const risk = st.metrics.burning_cells > 0
              ? Math.max(st.spread_risk[i] * 0.9, st.priority_risk[i])
              : staticData.ignition_risk[i] * 0.65 + staticData.vulnerability[i] * 0.35
            if (risk >= 0.55) {
              const alpha = Math.min(0.45, (risk - 0.52) * 0.85)
              r = lerp(r, 150, alpha)
              g = lerp(g, 117, alpha)
              b = lerp(b, 232, alpha)
            }
          }

          // Dynamic fire states override visual cell color
          if (fireState === 1) {
            const shimmer = 0.9 + 0.2 * Math.sin(now * 0.011 + x * 1.3 + y * 0.9)
            const t = Math.min(1, Math.max(0, intensity * shimmer))
            if (t >= 0.55) {
              const ht = (t - 0.55) / 0.45
              r = lerp(244, 254, ht)
              g = lerp(119, 215, ht)
              b = lerp(56, 72, ht)
            } else {
              const lt = t / 0.55
              r = lerp(235, 244, lt)
              g = lerp(70, 119, lt)
              b = lerp(38, 56, lt)
            }
          } else if (fireState === 2) {
            r = 30 * sh
            g = 34 * sh
            b = 42 * sh
          } else if (fireState === 3) {
            r = 212
            g = 172
            b = 96
          }

          ctx.fillStyle = `rgb(${r | 0},${g | 0},${b | 0})`
          ctx.fillRect(x * k, y * k, Math.ceil(k), Math.ceil(k))
        }
      }

      // 2. Topographic elevation contour lines (60 m bands)
      const contourStep = Math.max(35, Math.round((elevMax - elevMin) / 10))
      ctx.strokeStyle = 'rgba(237, 242, 250, 0.11)'
      ctx.lineWidth = 1
      ctx.beginPath()
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const i = y * n + x
          const b0 = Math.floor(staticData.elevation[i] / contourStep)
          if (x + 1 < n && Math.floor(staticData.elevation[i + 1] / contourStep) !== b0) {
            const px = Math.round((x + 1) * k) + 0.5
            ctx.moveTo(px, y * k)
            ctx.lineTo(px, (y + 1) * k)
          }
          if (y + 1 < n && Math.floor(staticData.elevation[i + n] / contourStep) !== b0) {
            const py = Math.round((y + 1) * k) + 0.5
            ctx.moveTo(x * k, py)
            ctx.lineTo((x + 1) * k, py)
          }
        }
      }
      ctx.stroke()

      // 3. Coordinate sector grid every 8 cells (0.8 km)
      ctx.strokeStyle = 'rgba(237, 242, 250, 0.08)'
      ctx.lineWidth = 1
      ctx.beginPath()
      for (let g = 8; g < n; g += 8) {
        const p = Math.round(g * k) + 0.5
        ctx.moveTo(p, 0)
        ctx.lineTo(p, W)
        ctx.moveTo(0, p)
        ctx.lineTo(W, p)
      }
      ctx.stroke()

      // 4. Crisp settlement outlines & Active fire perimeter ring
      ctx.strokeStyle = 'rgba(233, 172, 69, 0.45)'
      ctx.lineWidth = 1
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const i = y * n + x
          if (staticData.asset[i] > 0 && st.fire_state[i] === 0) {
            ctx.strokeRect(x * k + 1, y * k + 1, k - 2, k - 2)
          }
        }
      }

      // Active fire perimeter contour
      ctx.strokeStyle = 'rgba(255, 224, 130, 0.85)'
      ctx.lineWidth = 1.6
      ctx.beginPath()
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const i = y * n + x
          if (st.fire_state[i] !== 1) continue
          if (x === 0 || st.fire_state[i - 1] !== 1) {
            ctx.moveTo(x * k, y * k)
            ctx.lineTo(x * k, (y + 1) * k)
          }
          if (x === n - 1 || st.fire_state[i + 1] !== 1) {
            ctx.moveTo((x + 1) * k, y * k)
            ctx.lineTo((x + 1) * k, (y + 1) * k)
          }
          if (y === 0 || st.fire_state[i - n] !== 1) {
            ctx.moveTo(x * k, y * k)
            ctx.lineTo((x + 1) * k, y * k)
          }
          if (y === n - 1 || st.fire_state[i + n] !== 1) {
            ctx.moveTo(x * k, (y + 1) * k)
            ctx.lineTo((x + 1) * k, (y + 1) * k)
          }
        }
      }
      ctx.stroke()

      // 5. Depot / Command Base marker
      const [by, bx] = staticData.depot
      const dcx = (bx + 0.5) * k
      const dcy = (by + 0.5) * k
      ctx.fillStyle = 'rgba(229, 138, 66, 0.22)'
      ctx.beginPath()
      ctx.arc(dcx, dcy, k * 1.4, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#E58A42'
      ctx.strokeStyle = '#101820'
      ctx.lineWidth = 1.6
      ctx.beginPath()
      ctx.arc(dcx, dcy, k * 0.65, 0, Math.PI * 2)
      ctx.fill()
      ctx.stroke()

      // 6. Unit assignment vectors
      if (showVectors) {
        for (const u of st.units) {
          if (!u.target) continue
          const cur = anim.get(u.id) ?? { y: u.y, x: u.x }
          const ux = (cur.x + 0.5) * k
          const uy = (cur.y + 0.5) * k
          const tx = (u.target[1] + 0.5) * k
          const ty = (u.target[0] + 0.5) * k
          ctx.save()
          ctx.setLineDash([4, 4])
          ctx.lineWidth = 1.5
          ctx.strokeStyle =
            u.mode === 'break'
              ? 'rgba(229, 138, 66, 0.85)'
              : u.mode === 'refill'
                ? 'rgba(229, 138, 66, 0.55)'
                : 'rgba(213, 226, 236, 0.85)'
          ctx.beginPath()
          ctx.moveTo(ux, uy)
          ctx.lineTo(tx, ty)
          ctx.stroke()
          ctx.restore()
        }
      }

      // 7. Autonomous firefighting units
      for (const u of st.units) {
        const cur = anim.get(u.id) ?? { y: u.y, x: u.x }
        const cx = (cur.x + 0.5) * k
        const cy = (cur.y + 0.5) * k

        if (u.acted) {
          ctx.strokeStyle = `rgba(213, 226, 236, ${0.35 + 0.4 * pulse})`
          ctx.lineWidth = 2
          ctx.beginPath()
          ctx.arc(cx, cy, k * (1.4 + 0.4 * pulse), 0, Math.PI * 2)
          ctx.stroke()
        }

        const fill = u.charges > 0 ? '#D5E2EC' : '#8996A3'
        ctx.fillStyle = fill
        ctx.strokeStyle = '#101820'
        ctx.lineWidth = 1.8

        if (u.kind === 'engine') {
          ctx.beginPath()
          ctx.arc(cx, cy, k * 0.72, 0, Math.PI * 2)
          ctx.fill()
          ctx.stroke()
        } else if (u.kind === 'crew') {
          const s = k * 0.62
          ctx.fillRect(cx - s, cy - s, s * 2, s * 2)
          ctx.strokeRect(cx - s, cy - s, s * 2, s * 2)
        } else {
          const r = k * 0.9
          ctx.beginPath()
          ctx.moveTo(cx, cy - r)
          ctx.lineTo(cx + r, cy)
          ctx.lineTo(cx, cy + r)
          ctx.lineTo(cx - r, cy)
          ctx.closePath()
          ctx.fill()
          ctx.stroke()
        }
      }

      // 8. Selected & Hover cursors
      const drawCursor = (cy: number, cx: number, stroke: string) => {
        ctx.strokeStyle = stroke
        ctx.lineWidth = 2
        ctx.strokeRect(cx * k + 0.5, cy * k + 0.5, k - 1, k - 1)
      }
      if (selectedCellRef.current) drawCursor(selectedCellRef.current[0], selectedCellRef.current[1], '#F2F4F5')
      if (hoverCellRef.current) {
        drawCursor(hoverCellRef.current[0], hoverCellRef.current[1], clickMode === 'ignite' ? '#E58A42' : '#3677B8')
      }

      // 9. Clean GIS scale bar (bottom-left: 1.0 km = 10 cells)
      ctx.fillStyle = 'rgba(29, 41, 53, 0.94)'
      ctx.fillRect(12, W - 32, Math.round(10 * k) + 20, 22)
      ctx.strokeStyle = 'rgba(46, 62, 78, 1)'
      ctx.lineWidth = 1
      ctx.strokeRect(12, W - 32, Math.round(10 * k) + 20, 22)
      ctx.strokeStyle = '#D5E2EC'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(22, W - 16)
      ctx.lineTo(22 + 10 * k, W - 16)
      ctx.stroke()
      ctx.fillStyle = '#F2F4F5'
      ctx.font = '600 10px "IBM Plex Mono", monospace'
      ctx.textAlign = 'left'
      ctx.fillText('1.0 km', 22, W - 21)

      raf = requestAnimationFrame(render)
    }

    raf = requestAnimationFrame(render)
    return () => cancelAnimationFrame(raf)
  }, [layer, showRiskOverlay, showVectors, staticData, clickMode, n, elevMin, elevMax])

  const getCoords = (e: React.MouseEvent<HTMLCanvasElement>): [number, number] | null => {
    const cv = canvasRef.current
    if (!cv) return null
    const rect = cv.getBoundingClientRect()
    const x = Math.floor(((e.clientX - rect.left) / rect.width) * n)
    const y = Math.floor(((e.clientY - rect.top) / rect.height) * n)
    if (x < 0 || x >= n || y < 0 || y >= n) return null
    return [y, x]
  }

  const hoverIdx = hoverCell ? hoverCell[0] * n + hoverCell[1] : null

  return (
    <div className="relative w-full h-full flex items-center justify-center bg-obsidian rounded-lg border border-line overflow-hidden p-2">
      <canvas
        ref={canvasRef}
        width={768}
        height={768}
        className={`block aspect-square max-w-full max-h-full w-auto h-auto rounded border border-line/70 select-none ${
          clickMode === 'ignite' ? 'cursor-crosshair' : 'cursor-pointer'
        }`}
        style={{ width: 'min(100%, 66vh)', height: 'auto' }}
        onMouseMove={(e) => {
          const c = getCoords(e)
          hoverCellRef.current = c
          setHoverCell(c)
        }}
        onMouseLeave={() => {
          hoverCellRef.current = null
          setHoverCell(null)
        }}
        onClick={(e) => {
          const coords = getCoords(e)
          if (coords) onCellClick(coords[0], coords[1])
        }}
      />
      {hoverCell && hoverIdx !== null && (
        <div className="pointer-events-none absolute top-3 left-3 px-2.5 py-1 rounded bg-charcoal/90 border border-line text-[11px] text-ink tabular-nums shadow-md">
          Cell ({hoverCell[0]}, {hoverCell[1]}) · {Math.round(staticData.elevation[hoverIdx])} m · Risk{' '}
          {(Math.max(staticData.ignition_risk[hoverIdx], simState.priority_risk[hoverIdx])).toFixed(2)} ·{' '}
          <span className={clickMode === 'ignite' ? 'text-fire font-semibold' : 'text-agent font-semibold'}>
            {clickMode === 'ignite' ? 'Ignite' : 'Inspect'}
          </span>
        </div>
      )}
    </div>
  )
}
