import { useEffect, useRef } from 'react'
import { COLORS, makeChart, percentFormat, priceFormat, toggleFullscreen, toTime } from './lw.js'

// Kilka linii na jednym wykresie: porównanie kryptowalut (%) albo krzywa kapitału (USD).
export default function LinesChart({ series, unit = 'pct', height = 380 }) {
  const wrap = useRef(null)
  const el = useRef(null)
  const chartRef = useRef(null)

  useEffect(() => {
    const chart = makeChart(el.current)
    chartRef.current = chart
    return () => { chartRef.current = null; chart.remove() }
  }, [])

  useEffect(() => {
    const chart = chartRef.current
    if (!chart || !series?.length) return
    const created = series.map((s, i) => {
      const sample = s.points.at(-1)?.value
      const line = chart.addLineSeries({
        color: s.color || COLORS.series[i % COLORS.series.length],
        lineWidth: s.width || 2,
        lineStyle: s.dashed ? 2 : 0,
        priceFormat: unit === 'pct' ? percentFormat : priceFormat(sample),
        title: s.label,
      })
      line.setData(s.points.map((p) => ({ time: toTime(p.t), value: p.value })))
      return line
    })
    chart.timeScale().fitContent()
    // Wykres mógł zostać już usunięty (odmontowanie komponentu) — wtedy serii nie usuwamy.
    return () => { if (chartRef.current === chart) created.forEach((l) => chart.removeSeries(l)) }
  }, [series, unit])

  return (
    <div className="lines-chart" ref={wrap}>
      <button className="btn btn-icon fs-btn" onClick={() => toggleFullscreen(wrap.current)} title="Pełny ekran" aria-label="Pełny ekran">
        <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>
      </button>
      <div ref={el} style={{ height }} />
    </div>
  )
}
