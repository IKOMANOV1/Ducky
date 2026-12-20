import { Line } from 'react-chartjs-2'
import { timeLabel } from './chartSetup.js'

export default function PriceChart({ candles, symbol }) {
  const data = {
    labels: candles.map((c) => timeLabel(c.t)),
    datasets: [{
      label: `${symbol}/USDT — cena zamknięcia`,
      data: candles.map((c) => c.c),
      borderColor: '#2563eb',
      backgroundColor: 'rgba(37, 99, 235, 0.08)',
      fill: true,
      pointRadius: 0,
      borderWidth: 1.5,
      tension: 0.1,
    }],
  }
  const options = {
    responsive: true,
    interaction: { mode: 'index', intersect: false },
    plugins: { legend: { display: true } },
    scales: { x: { ticks: { maxTicksLimit: 8 } } },
  }
  return <Line data={data} options={options} />
}
