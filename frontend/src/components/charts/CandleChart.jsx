import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from 'react'
import usePersisted from '../../usePersisted.js'
import { LineStyle } from 'lightweight-charts'
import { COLORS, makeChart, priceFormat, sma, toggleFullscreen, toTime } from './lw.js'

const RANGES = [
  ['1 dzień', 1],
  ['7 dni', 7],
  ['30 dni', 30],
]

// Wykres świecowy z wolumenem, średnimi kroczącymi, znacznikami ruchów i zsynchronizowanym panelem RSI.
const CandleChart = forwardRef(function CandleChart({ candles, moves = [] }, ref) {
  const wrapRef = useRef(null)
  const priceEl = useRef(null)
  const rsiEl = useRef(null)
  const api = useRef(null)
  const [mode, setMode] = usePersisted('chart.mode', 'candles', (v) => v === 'candles' || v === 'line')
  const [show, setShow] = usePersisted('chart.layers', { sma20: true, sma50: false, volume: true }, (v) => v && typeof v === 'object')

  useEffect(() => {
    const chart = makeChart(priceEl.current)
    const rsiChart = makeChart(rsiEl.current, { timeScale: { visible: false }, layout: { attributionLogo: false } })
    const candle = chart.addCandlestickSeries({
      upColor: COLORS.up, downColor: COLORS.down, wickUpColor: COLORS.up, wickDownColor: COLORS.down, borderVisible: false,
    })
    const area = chart.addAreaSeries({
      lineColor: COLORS.series[0], topColor: 'rgba(47,91,234,0.18)', bottomColor: 'rgba(47,91,234,0)', lineWidth: 2, visible: false,
    })
    candle.priceScale().applyOptions({ scaleMargins: { top: 0.06, bottom: 0.24 } })
    const volume = chart.addHistogramSeries({ priceScaleId: 'vol', priceFormat: { type: 'volume' }, lastValueVisible: false, priceLineVisible: false })
    chart.priceScale('vol').applyOptions({ scaleMargins: { top: 0.82, bottom: 0 } })
    const lineOpts = { lineWidth: 1.5, priceLineVisible: false, lastValueVisible: false, crosshairMarkerVisible: false }
    const sma20 = chart.addLineSeries({ ...lineOpts, color: '#F2B705' })
    const sma50 = chart.addLineSeries({ ...lineOpts, color: '#7A5AF8', visible: false })

    const rsiLine = rsiChart.addLineSeries({
      color: '#7A5AF8', lineWidth: 1.5, priceLineVisible: false,
      priceFormat: { type: 'price', precision: 0, minMove: 1 },
      autoscaleInfoProvider: () => ({ priceRange: { minValue: 0, maxValue: 100 } }),
    })
    rsiChart.priceScale('right').applyOptions({ scaleMargins: { top: 0.08, bottom: 0.08 } })
    for (const price of [70, 30]) {
      rsiLine.createPriceLine({ price, color: '#A6B0C3', lineStyle: LineStyle.Dashed, lineWidth: 1, axisLabelVisible: true, title: '' })
    }

    // Synchronizacja przybliżenia i przesunięcia obu paneli.
    let syncing = false
    const link = (from, to) => from.timeScale().subscribeVisibleLogicalRangeChange((range) => {
      if (!range || syncing) return
      syncing = true
      to.timeScale().setVisibleLogicalRange(range)
      syncing = false
    })
    link(chart, rsiChart)
    link(rsiChart, chart)

    api.current = { chart, rsiChart, candle, area, volume, sma20, sma50, rsiLine }
    return () => { chart.remove(); rsiChart.remove() }
  }, [])

  useEffect(() => {
    const a = api.current
    if (!a || !candles?.length) return
    const fmt = priceFormat(candles.at(-1).c)
    for (const s of [a.candle, a.area, a.sma20, a.sma50]) s.applyOptions({ priceFormat: fmt })
    const times = candles.map((c) => toTime(c.t))
    a.candle.setData(candles.map((c, i) => ({ time: times[i], open: c.o, high: c.h, low: c.l, close: c.c })))
    a.area.setData(candles.map((c, i) => ({ time: times[i], value: c.c })))
    a.volume.setData(candles.map((c, i) => ({
      time: times[i], value: c.v, color: c.c >= c.o ? 'rgba(22,199,132,0.35)' : 'rgba(234,57,67,0.35)',
    })))
    const closes = candles.map((c) => c.c)
    const line = (values) => values.map((v, i) => (v == null ? { time: times[i] } : { time: times[i], value: v }))
    a.sma20.setData(line(sma(closes, 20)))
    a.sma50.setData(line(sma(closes, 50)))
    a.rsiLine.setData(line(candles.map((c) => c.rsi)))
    a.chart.timeScale().fitContent()
  }, [candles])

  useEffect(() => {
    const a = api.current
    if (!a || !candles?.length) return
    const times = candles.map((c) => c.t)
    const snap = (t) => { // znacznik musi trafić w istniejącą świecę
      let lo = 0, hi = times.length - 1
      if (t < times[0] || t > times[hi] + 86_400_000) return null
      while (lo < hi) { const mid = (lo + hi + 1) >> 1; if (times[mid] <= t) lo = mid; else hi = mid - 1 }
      return times[lo]
    }
    const markers = moves
      .map((m) => ({ m, t: snap(m.t) }))
      .filter((x) => x.t != null)
      .map(({ m, t }) => ({
        time: toTime(t),
        position: m.direction === 'up' ? 'belowBar' : 'aboveBar',
        color: m.direction === 'up' ? COLORS.up : COLORS.down,
        shape: m.direction === 'up' ? 'arrowUp' : 'arrowDown',
        text: `${m.change_pct > 0 ? '+' : ''}${m.change_pct.toFixed(1)}%`,
      }))
      .sort((x, y) => x.time - y.time)
    a.candle.setMarkers(markers)
    a.area.setMarkers(markers)
  }, [moves, candles])

  useEffect(() => {
    const a = api.current
    if (!a) return
    a.candle.applyOptions({ visible: mode === 'candles' })
    a.area.applyOptions({ visible: mode === 'line' })
    a.sma20.applyOptions({ visible: show.sma20 })
    a.sma50.applyOptions({ visible: show.sma50 })
    a.volume.applyOptions({ visible: show.volume })
  }, [mode, show])

  const showDays = (days) => {
    const a = api.current
    if (!a || !candles?.length) return
    const to = toTime(candles.at(-1).t)
    a.chart.timeScale().setVisibleRange({ from: to - days * 86400, to })
  }

  useImperativeHandle(ref, () => ({
    focus(t) {
      const a = api.current
      if (!a) return
      const center = toTime(t)
      a.chart.timeScale().setVisibleRange({ from: center - 18 * 3600, to: center + 18 * 3600 })
      wrapRef.current?.scrollIntoView({ behavior: 'smooth', block: 'center' })
    },
  }))

  const toggle = (key) => setShow((s) => ({ ...s, [key]: !s[key] }))

  return (
    <div className="candle-chart" ref={wrapRef}>
      <div className="chart-tools">
        <div className="segmented" role="group" aria-label="Typ wykresu">
          <button className={mode === 'candles' ? 'active' : ''} onClick={() => setMode('candles')}>Świece</button>
          <button className={mode === 'line' ? 'active' : ''} onClick={() => setMode('line')}>Linia</button>
        </div>
        <div className="toggles">
          <label><input type="checkbox" checked={show.sma20} onChange={() => toggle('sma20')} /> <span className="dot" style={{ background: '#F2B705' }} />SMA 20</label>
          <label><input type="checkbox" checked={show.sma50} onChange={() => toggle('sma50')} /> <span className="dot" style={{ background: '#7A5AF8' }} />SMA 50</label>
          <label><input type="checkbox" checked={show.volume} onChange={() => toggle('volume')} /> Wolumen</label>
        </div>
        <div className="grow" />
        <div className="segmented" role="group" aria-label="Zakres widoku">
          {RANGES.map(([label, days]) => <button key={label} onClick={() => showDays(days)}>{label}</button>)}
          <button onClick={() => api.current?.chart.timeScale().fitContent()}>Całość</button>
        </div>
        <button className="btn btn-icon" onClick={() => toggleFullscreen(wrapRef.current)} title="Pełny ekran" aria-label="Pełny ekran">
          <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></svg>
        </button>
      </div>
      <div className="price-pane" ref={priceEl} />
      <div className="pane-label">RSI (14)</div>
      <div className="rsi-pane" ref={rsiEl} />
      <p className="chart-hint">Kółko myszy lub gest na gładziku przybliża wykres, przeciąganie przesuwa go w czasie. Strzałki oznaczają istotne ruchy ceny.</p>
    </div>
  )
})

export default CandleChart
