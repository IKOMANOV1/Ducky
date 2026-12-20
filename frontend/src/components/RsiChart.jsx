import { Line } from 'react-chartjs-2'
import { timeLabel } from './chartSetup.js'

// Poziomy 70 (wykupienie) i 30 (wyprzedanie) wg J. W. Wildera.
export default function RsiChart({ candles }) {
  const labels = candles.map((c) => timeLabel(c.t))
  const level = (value, label) => ({
    label, data: candles.map(() => value), borderColor: '#9ca3af', borderDash: [4, 4], borderWidth: 1, pointRadius: 0,
  })
  const data = {
    labels,
    datasets: [
      { label: 'RSI(14)', data: candles.map((c) => c.rsi), borderColor: '#7c3aed', pointRadius: 0, borderWidth: 1.5 },
      level(70, 'Wykupienie (70)'),
      level(30, 'Wyprzedanie (30)'),
    ],
  }
  const options = {
    responsive: true,
    aspectRatio: 4,
    interaction: { mode: 'index', intersect: false },
    scales: { y: { min: 0, max: 100 }, x: { ticks: { maxTicksLimit: 8 } } },
  }
  return <Line data={data} options={options} />
}
