// Drobne elementy interfejsu używane w wielu miejscach.
import { percent, rsiZone } from '../format.js'

export function Logo() {
  return (
    <a href="#/" className="logo" aria-label="Ducky — strona główna">
      <svg width="28" height="28" viewBox="0 0 28 28" aria-hidden="true">
        <circle cx="12" cy="12" r="9" fill="#F2B705" />
        <path d="M19 11.5h6.5a1.5 1.5 0 0 1 0 3H19z" fill="#E07B00" />
        <circle cx="13.5" cy="9.5" r="1.6" fill="#0D1421" />
        <path d="M4 21c3 3.2 9 4.4 14 1.6" stroke="#0D1421" strokeWidth="1.6" fill="none" strokeLinecap="round" />
      </svg>
      <span>Ducky</span>
    </a>
  )
}

export function Change({ value }) {
  if (value == null) return <span className="muted">—</span>
  const up = value >= 0
  return (
    <span className={`change ${up ? 'up' : 'down'}`}>
      <svg width="8" height="8" viewBox="0 0 8 8" aria-hidden="true">
        <path d={up ? 'M4 1l3.5 5h-7z' : 'M4 7L.5 2h7z'} fill="currentColor" />
      </svg>
      {percent(value)}
    </span>
  )
}

export function Rsi({ value }) {
  if (value == null) return <span className="muted">—</span>
  const zone = rsiZone(value)
  return (
    <span className={`rsi ${zone ? `rsi-${zone.key}` : ''}`} title={zone ? zone.text : 'Strefa neutralna'}>
      {value.toFixed(0)}
    </span>
  )
}

const COIN_COLORS = {
  BTC: '#F7931A', ETH: '#627EEA', BNB: '#F0B90B', SOL: '#9945FF', XRP: '#23292F', DOGE: '#C2A633',
  ADA: '#0033AD', TRX: '#EB0029', AVAX: '#E84142', LINK: '#2A5ADA', DOT: '#E6007A', LTC: '#345D9D',
  TON: '#0098EA', SUI: '#4DA2FF', PEPE: '#3D9970',
}

export function CoinIcon({ symbol, size = 24 }) {
  return (
    <span className="coin-icon" style={{ width: size, height: size, background: COIN_COLORS[symbol] || '#616E85', fontSize: size * 0.42 }}
      aria-hidden="true">
      {symbol.slice(0, 1)}
    </span>
  )
}

export function Sparkline({ points, width = 136, height = 40 }) {
  if (!points || points.length < 2) return null
  const min = Math.min(...points)
  const max = Math.max(...points)
  const span = max - min || 1
  const d = points
    .map((p, i) => `${i === 0 ? 'M' : 'L'}${((i / (points.length - 1)) * width).toFixed(1)} ${(height - 2 - ((p - min) / span) * (height - 4)).toFixed(1)}`)
    .join('')
  const up = points.at(-1) >= points[0]
  return (
    <svg width={width} height={height} viewBox={`0 0 ${width} ${height}`} className="sparkline" role="img"
      aria-label={up ? 'Wzrost w ostatnich 7 dniach' : 'Spadek w ostatnich 7 dniach'}>
      <path d={d} fill="none" stroke={up ? 'var(--up)' : 'var(--down)'} strokeWidth="1.5" strokeLinejoin="round" />
    </svg>
  )
}

export function Star({ active, onClick, label }) {
  return (
    <button type="button" className={`star ${active ? 'on' : ''}`} onClick={onClick} aria-pressed={active} aria-label={label}>
      <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
        <path d="M12 3.2l2.7 5.6 6.1.8-4.5 4.2 1.1 6-5.4-2.9-5.4 2.9 1.1-6L3.2 9.6l6.1-.8z"
          fill={active ? '#F2B705' : 'none'} stroke={active ? '#F2B705' : 'currentColor'} strokeWidth="1.6" strokeLinejoin="round" />
      </svg>
    </button>
  )
}
