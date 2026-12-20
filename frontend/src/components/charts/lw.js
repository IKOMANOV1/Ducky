// Wspólna konfiguracja wykresów lightweight-charts (TradingView, licencja Apache 2.0).
import { createChart, CrosshairMode } from 'lightweight-charts'

export const COLORS = {
  up: '#16C784',
  down: '#EA3943',
  grid: '#EFF2F5',
  text: '#616E85',
  series: ['#2F5BEA', '#F2B705', '#7A5AF8', '#16C784', '#EA3943', '#0098EA'],
}

export function makeChart(el, { layout = {}, ...options } = {}) {
  return createChart(el, {
    autoSize: true,
    layout: {
      background: { color: '#FFFFFF' },
      textColor: COLORS.text,
      fontFamily: "'IBM Plex Sans', system-ui, sans-serif",
      fontSize: 12,
      ...layout,
    },
    grid: { vertLines: { color: '#F5F7FA' }, horzLines: { color: COLORS.grid } },
    rightPriceScale: { borderVisible: false },
    timeScale: { borderVisible: false, timeVisible: true, secondsVisible: false, rightOffset: 3 },
    crosshair: { mode: CrosshairMode.Normal },
    localization: { locale: 'pl-PL' },
    ...options,
  })
}

// Biblioteka traktuje czas jako UTC — przesuwamy go, aby osie pokazywały czas lokalny.
export const toTime = (ms) => Math.floor(ms / 1000) - new Date(ms).getTimezoneOffset() * 60

export function priceFormat(sample) {
  const p = Math.abs(sample || 1)
  const precision = p >= 1 ? 2 : p >= 0.01 ? 5 : 8
  return { type: 'price', precision, minMove: 10 ** -precision }
}

export const percentFormat = {
  type: 'custom',
  formatter: (v) => `${v > 0 ? '+' : ''}${v.toLocaleString('pl-PL', { maximumFractionDigits: 2 })}%`,
  minMove: 0.01,
}

export function sma(values, window) {
  const out = []
  let sum = 0
  values.forEach((v, i) => {
    sum += v
    if (i >= window) sum -= values[i - window]
    out.push(i >= window - 1 ? sum / window : null)
  })
  return out
}

export function toggleFullscreen(el) {
  if (!document.fullscreenElement) el?.requestFullscreen?.()
  else document.exitFullscreen?.()
}
