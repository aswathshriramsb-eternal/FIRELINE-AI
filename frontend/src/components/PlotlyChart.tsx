import { useEffect, useRef } from 'react'
import Plotly from 'plotly.js-dist-min'

interface PlotlyChartProps {
  data: Record<string, unknown>[]
  layout: Record<string, unknown>
  className?: string
}

export function PlotlyChart({ data, layout, className = 'w-full h-56' }: PlotlyChartProps) {
  const ref = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return
    Plotly.react(
      el,
      data,
      {
        paper_bgcolor: 'transparent',
        plot_bgcolor: '#1D2935',
        font: {
          color: '#8996A3',
          size: 11,
          family: 'Inter, "IBM Plex Sans", system-ui, -apple-system, sans-serif',
        },
        margin: { l: 44, r: 16, t: 24, b: 34 },
        ...layout,
      },
      { displayModeBar: false, responsive: true },
    )
  }, [data, layout])

  useEffect(() => {
    const el = ref.current
    return () => {
      if (el) Plotly.purge(el)
    }
  }, [])

  return <div ref={ref} className={className} />
}
