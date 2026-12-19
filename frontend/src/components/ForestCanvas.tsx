import { useEffect, useRef, useState } from 'react'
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
  0: [42, 60, 74],    // non-flammable water/rock
  1: [110, 146, 72],  // grassland
  2: [68, 122, 62],   // shrubland
  3: [40, 96, 52],    // mixed forest
  4: [24, 72, 42],    // dense forest
  5: [222, 210, 178], // settlement / asset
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
      const s = 1 + (e(y + 1, x + 1) - e(y - 1, x - 1)) * 0.0055
      shade[y * n + x] = Math.min(1.32, Math.max(0.68, s))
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
  const [hoverCell, setHoverCell] = useState<[number, number] | null>(null)

  const n = staticData.grid_size

  useEffect(() => {
    shadeRef.current = computeShade(staticData.elevation, n)
  }, [staticData.elevation, n])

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

  // Continuous smooth animation loop (interpolates units & flame shimmer without touching simulation math)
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

      // Interpolate displayed unit coordinates smoothly toward actual simulated cell positions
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

      // Draw 64x64 grid cells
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
            const c = VEG_RGB[staticData.veg_type[i]] ?? [40, 96, 52]
            r = c[0] * sh
            g = c[1] * sh
            b = c[2] * sh
            // Subtle road network hint
            if (staticData.dist_road_m[i] <= 55 && staticData.veg_type[i] !== 5) {
              r = lerp(r, 118, 0.52)
              g = lerp(g, 110, 0.52)
              b = lerp(b, 98, 0.52)
            }
          } else if (layer === 'elevation') {
            ;[r, g, b] = rampColor(staticData.elevation[i], 700, 1125, [30, 52, 46], [210, 194, 158])
            r *= 0.8 + 0.35 * (sh - 0.8)
            g *= 0.8 + 0.35 * (sh - 0.8)
            b *= 0.8 + 0.35 * (sh - 0.8)
          } else if (layer === 'fuel') {
            ;[r, g, b] = rampColor(st.fuel_availability[i], 0, 1.0, [24, 34, 32], [212, 162, 48])
          } else if (layer === 'moisture') {
            ;[r, g, b] = rampColor(st.moisture[i], 4, 32, [146, 84, 38], [32, 128, 162])
          } else if (layer === 'wind_exposure') {
            ;[r, g, b] = rampColor(st.wind_exposure[i], 0.55, 1.4, [32, 62, 112], [224, 102, 44])
          } else if (layer === 'ai_risk') {
            const v = Math.max(staticData.ignition_risk[i], st.priority_risk[i])
            ;[r, g, b] = rampColor(v, 0, 1, [22, 28, 34], [168, 85, 247])
          } else if (layer === 'spread_risk') {
            ;[r, g, b] = rampColor(st.spread_risk[i], 0, 1, [22, 28, 34], [192, 72, 242])
          } else if (layer === 'vulnerability') {
            ;[r, g, b] = rampColor(staticData.vulnerability[i], 0, 1, [22, 28, 34], [168, 85, 247])
          }

          // Purple AI high-risk predicted zone overlay (active on top of terrain)
          if (showRiskOverlay && fireState === 0) {
            const risk = st.metrics.burning_cells > 0
              ? Math.max(st.spread_risk[i] * 0.9, st.priority_risk[i])
              : staticData.ignition_risk[i] * 0.65 + staticData.vulnerability[i] * 0.35
            if (risk > 0.32) {
              const alpha = Math.min(0.68, (risk - 0.32) * 0.95)
              r = lerp(r, 168, alpha)
              g = lerp(g, 85, alpha)
              b = lerp(b, 247, alpha)
            }
          }

          // Dynamic fire states override visual cell color
          if (fireState === 1) {
            // Active fire: yellow/orange for moderate intensity, vivid red for high intensity
            const shimmer = 0.88 + 0.24 * Math.sin(now * 0.012 + x * 1.3 + y * 0.9)
            const t = Math.min(1, Math.max(0, intensity * shimmer))
            if (t >= 0.6) {
              const ht = (t - 0.6) / 0.4
              r = lerp(249, 232, ht)
              g = lerp(94, 34, ht)
              b = lerp(20, 26, ht)
            } else {
              const lt = t / 0.6
              r = lerp(250, 249, lt)
              g = lerp(204, 115, lt)
              b = lerp(42, 22, lt)
            }
          } else if (fireState === 2) {
            // Dark grey burned area
            r = 46 * sh
            g = 48 * sh
            b = 52 * sh
          } else if (fireState === 3) {
            // Cleared firebreak line
            r = 196
            g = 166
            b = 104
          }

          ctx.fillStyle = `rgb(${r | 0},${g | 0},${b | 0})`
          ctx.fillRect(x * k, y * k, Math.ceil(k), Math.ceil(k))
        }
      }

      // Subtle coordinate gridlines every 8 cells (0.8 km)
      ctx.strokeStyle = 'rgba(255,255,255,0.06)'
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

      // Highlight settlements with subtle crisp frame
      ctx.strokeStyle = 'rgba(245,235,204,0.55)'
      ctx.lineWidth = 1
      for (let y = 0; y < n; y++) {
        for (let x = 0; x < n; x++) {
          const i = y * n + x
          if (staticData.asset[i] > 0 && st.fire_state[i] === 0) {
            ctx.strokeRect(x * k + 0.5, y * k + 0.5, k - 1, k - 1)
          }
        }
      }

      // Depot / Command Base marker (amber hexagon-like ring)
      const [by, bx] = staticData.depot
      const dcx = (bx + 0.5) * k
      const dcy = (by + 0.5) * k
      ctx.fillStyle = 'rgba(251, 191, 36, 0.25)'
      ctx.beginPath()
      ctx.arc(dcx, dcy, k * 1.4, 0, Math.PI * 2)
      ctx.fill()
      ctx.fillStyle = '#fbbf24'
      ctx.strokeStyle = '#0e1114'
      ctx.lineWidth = 1.5
      ctx.beginPath()
      ctx.arc(dcx, dcy, k * 0.68, 0, Math.PI * 2)
      ctx.fill()
      ctx.stroke()

      // Draw unit target assignment vectors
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
          ctx.lineWidth = 1.3
          ctx.strokeStyle =
            u.mode === 'break'
              ? 'rgba(210, 176, 106, 0.72)'
              : u.mode === 'refill'
                ? 'rgba(251, 191, 36, 0.55)'
                : 'rgba(56, 189, 248, 0.68)'
          ctx.beginPath()
          ctx.moveTo(ux, uy)
          ctx.lineTo(tx, ty)
          ctx.stroke()
          ctx.restore()
        }
      }

      // Draw autonomous firefighting units (blue markers, distinct shape by role)
      for (const u of st.units) {
        const cur = anim.get(u.id) ?? { y: u.y, x: u.x }
        const cx = (cur.x + 0.5) * k
        const cy = (cur.y + 0.5) * k

        if (u.acted) {
          ctx.strokeStyle = `rgba(56, 189, 248, ${0.45 + 0.5 * pulse})`
          ctx.lineWidth = 2
          ctx.beginPath()
          ctx.arc(cx, cy, k * (1.5 + 0.6 * pulse), 0, Math.PI * 2)
          ctx.stroke()
        }

        const fill =
          u.kind === 'engine'
            ? '#38bdf8'
            : u.kind === 'crew'
              ? '#60a5fa'
              : '#0ea5e9'
        ctx.fillStyle = u.charges > 0 ? fill : '#64748b'
        ctx.strokeStyle = '#090c10'
        ctx.lineWidth = 1.8

        if (u.kind === 'engine') {
          ctx.beginPath()
          ctx.arc(cx, cy, k * 0.78, 0, Math.PI * 2)
          ctx.fill()
          ctx.stroke()
        } else if (u.kind === 'crew') {
          const s = k * 0.68
          ctx.fillRect(cx - s, cy - s, s * 2, s * 2)
          ctx.strokeRect(cx - s, cy - s, s * 2, s * 2)
        } else {
          // Helicopter diamond
          const r = k * 0.95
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

      // Selected / hovered cell crosshair
      const drawCursor = (cy: number, cx: number, stroke: string) => {
        ctx.strokeStyle = stroke
        ctx.lineWidth = 2
        ctx.strokeRect(cx * k + 0.5, cy * k + 0.5, k - 1, k - 1)
      }
      if (selectedCell) drawCursor(selectedCell[0], selectedCell[1], '#f8fafc')
      if (hoverCell) drawCursor(hoverCell[0], hoverCell[1], clickMode === 'ignite' ? '#fb923c' : '#38bdf8')

      // Wind compass overlay (top-right corner)
      const ox = W - 46
      const oy = 46
      const rad = (st.weather.to_deg * Math.PI) / 180
      const len = Math.min(28, 12 + st.weather.speed_ms * 1.4)
      ctx.fillStyle = 'rgba(14, 17, 20, 0.76)'
      ctx.beginPath()
      ctx.arc(ox, oy, 36, 0, Math.PI * 2)
      ctx.fill()
      ctx.strokeStyle = 'rgba(255,255,255,0.16)'
      ctx.lineWidth = 1
      ctx.stroke()

      ctx.fillStyle = '#939ea9'
      ctx.font = '600 9px system-ui, sans-serif'
      ctx.textAlign = 'center'
      ctx.fillText('N', ox, oy - 24)

      const dx = Math.sin(rad)
      const dy = -Math.cos(rad)
      const x1 = ox - dx * (len * 0.5)
      const y1 = oy - dy * (len * 0.5)
      const x2 = ox + dx * (len * 0.5)
      const y2 = oy + dy * (len * 0.5)
      ctx.strokeStyle = '#fbbf24'
      ctx.fillStyle = '#fbbf24'
      ctx.lineWidth = 2.4
      ctx.beginPath()
      ctx.moveTo(x1, y1)
      ctx.lineTo(x2, y2)
      ctx.stroke()
      ctx.beginPath()
      ctx.moveTo(x2, y2)
      ctx.lineTo(x2 - dx * 8 + dy * 5, y2 - dy * 8 - dx * 5)
      ctx.lineTo(x2 - dx * 8 - dy * 5, y2 - dy * 8 + dx * 5)
      ctx.closePath()
      ctx.fill()

      // Scale bar (bottom-left: 1 km = 10 cells)
      ctx.fillStyle = 'rgba(14, 17, 20, 0.78)'
      ctx.fillRect(10, W - 28, Math.round(10 * k) + 16, 20)
      ctx.strokeStyle = '#e6e2d8'
      ctx.lineWidth = 2
      ctx.beginPath()
      ctx.moveTo(18, W - 15)
      ctx.lineTo(18 + 10 * k, W - 15)
      ctx.stroke()
      ctx.fillStyle = '#e6e2d8'
      ctx.font = '500 10px system-ui, sans-serif'
      ctx.textAlign = 'left'
      ctx.fillText('1.0 km', 18, W - 20)

      raf = requestAnimationFrame(render)
    }

    raf = requestAnimationFrame(render)
    return () => cancelAnimationFrame(raf)
  }, [layer, showRiskOverlay, showVectors, staticData, clickMode, selectedCell, hoverCell, n])

  const getCoords = (e: React.MouseEvent<HTMLCanvasElement>): [number, number] | null => {
    const cv = canvasRef.current
    if (!cv) return null
    const rect = cv.getBoundingClientRect()
    const x = Math.floor(((e.clientX - rect.left) / rect.width) * n)
    const y = Math.floor(((e.clientY - rect.top) / rect.height) * n)
    if (x < 0 || x >= n || y < 0 || y >= n) return null
    return [y, x]
  }

  return (
    <div className="relative w-full h-full flex items-center justify-center bg-[#0a0d10] rounded-lg border border-line overflow-hidden p-1.5">
      <canvas
        ref={canvasRef}
        width={640}
        height={640}
        className={`block aspect-square max-w-full max-h-full w-auto h-auto select-none ${
          clickMode === 'ignite' ? 'cursor-crosshair' : 'cursor-pointer'
        }`}
        style={{ width: 'min(100%, 66vh)', height: 'auto' }}
        onMouseMove={(e) => setHoverCell(getCoords(e))}
        onMouseLeave={() => setHoverCell(null)}
        onClick={(e) => {
          const coords = getCoords(e)
          if (coords) onCellClick(coords[0], coords[1])
        }}
      />
      {hoverCell && (
        <div className="pointer-events-none absolute top-2.5 left-2.5 px-2.5 py-1 rounded bg-[#0e1114]/85 border border-line text-[11px] text-ink tabular-nums backdrop-blur-xs">
          Cell ({hoverCell[0]}, {hoverCell[1]}) · {(hoverCell[1] * 0.1).toFixed(1)} km E, {(hoverCell[0] * 0.1).toFixed(1)} km S ·{' '}
          <span className={clickMode === 'ignite' ? 'text-orange-400 font-medium' : 'text-sky-400 font-medium'}>
            {clickMode === 'ignite' ? 'Click to ignite' : 'Click to inspect'}
          </span>
        </div>
      )}
    </div>
  )
}
