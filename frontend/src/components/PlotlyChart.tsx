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
        plot_bgcolor: '#12161a',
        font: { color: '#c8d0d8', size: 11, family: 'Inter, system-ui, sans-serif' },
        margin: { l: 44, r: 16, t: 28, b: 36 },
        ...layout,
      },
      { displayModeBar: false, responsive: true },
    )
    return () => {
      // Keep chart smooth during rapid stepping; purge only on unmount below
    }
  }, [data, layout])

  useEffect(() => {
    const el = ref.current
    return () => {
      if (el) Plotly.purge(el)
    }
  }, [])

  return <div ref={ref} className={className} />
}
