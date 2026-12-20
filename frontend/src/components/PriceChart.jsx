import { Line } from 'react-chartjs-2'
import { baseOptions, timeLabel } from './chartSetup.js'
import { price } from '../format.js'

const axisPrice = (v) => (v >= 1000
  ? new Intl.NumberFormat('pl-PL', { maximumFractionDigits: 0 }).format(v)
  : price(v).replace(/\s?USD$/, ''))

export default function PriceChart({ candles }) {
  if (!candles.length) return <div className="chart-loading">Brak danych do wykresu.</div>
  const up = candles.at(-1).c >= candles[0].c
  const color = up ? '#16C784' : '#EA3943'
  const data = {
    labels: candles.map((c) => timeLabel(c.t)),
    datasets: [{
      data: candles.map((c) => c.c),
      borderColor: color,
      borderWidth: 1.75,
      pointRadius: 0,
      pointHoverRadius: 4,
      fill: true,
      backgroundColor: (ctx) => {
        const { chart } = ctx
        if (!chart.chartArea) return 'transparent'
        const g = chart.ctx.createLinearGradient(0, chart.chartArea.top, 0, chart.chartArea.bottom)
        g.addColorStop(0, up ? 'rgba(22,199,132,0.16)' : 'rgba(234,57,67,0.16)')
        g.addColorStop(1, 'rgba(255,255,255,0)')
        return g
      },
      tension: 0.15,
    }],
  }
  const options = {
    ...baseOptions,
    plugins: {
      ...baseOptions.plugins,
      tooltip: { ...baseOptions.plugins.tooltip, callbacks: { label: (ctx) => `Cena: ${price(ctx.parsed.y)}` } },
    },
    scales: {
      ...baseOptions.scales,
      y: { ...baseOptions.scales.y, ticks: { callback: axisPrice } },
    },
  }
  return <Line data={data} options={options} />
}
