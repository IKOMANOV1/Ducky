import { Line } from 'react-chartjs-2'
import { baseOptions, timeLabel } from './chartSetup.js'

// Poziomy 70 (wykupienie) i 30 (wyprzedanie) wg J. W. Wildera.
export default function RsiChart({ candles }) {
  if (!candles.length) return null
  const level = (value) => ({
    data: candles.map(() => value), borderColor: '#A6B0C3', borderDash: [4, 4], borderWidth: 1, pointRadius: 0, pointHoverRadius: 0,
  })
  const data = {
    labels: candles.map((c) => timeLabel(c.t)),
    datasets: [
      { data: candles.map((c) => c.rsi), borderColor: '#7A5AF8', borderWidth: 1.5, pointRadius: 0, pointHoverRadius: 3 },
      level(70),
      level(30),
    ],
  }
  const options = {
    ...baseOptions,
    plugins: {
      ...baseOptions.plugins,
      tooltip: {
        ...baseOptions.plugins.tooltip,
        filter: (item) => item.datasetIndex === 0,
        callbacks: { label: (ctx) => `RSI: ${ctx.parsed.y?.toFixed(1)}` },
      },
    },
    scales: {
      x: { ...baseOptions.scales.x, ticks: { display: false } },
      y: {
        ...baseOptions.scales.y, min: 0, max: 100,
        afterBuildTicks: (axis) => { axis.ticks = [0, 30, 70, 100].map((value) => ({ value })) },
      },
    },
  }
  return <Line data={data} options={options} />
}
