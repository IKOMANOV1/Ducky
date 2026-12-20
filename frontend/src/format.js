// Formatowanie liczb i dat po polsku.

const usd = (digits) =>
  new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'USD', minimumFractionDigits: digits, maximumFractionDigits: digits })

export function price(value) {
  if (value == null) return '—'
  if (value >= 1) return usd(2).format(value)
  if (value >= 0.01) return usd(4).format(value)
  // Bardzo tanie tokeny (np. PEPE): 4 cyfry znaczące.
  return new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'USD', maximumSignificantDigits: 4 }).format(value)
}

export const compactUsd = (value) =>
  value == null ? '—' : new Intl.NumberFormat('pl-PL', { style: 'currency', currency: 'USD', notation: 'compact', maximumFractionDigits: 2 }).format(value)

export const percent = (value) =>
  value == null ? '—' : `${Math.abs(value).toLocaleString('pl-PL', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}%`

const rtf = new Intl.RelativeTimeFormat('pl', { numeric: 'auto' })

export function timeAgo(iso) {
  const s = (Date.now() - new Date(iso).getTime()) / 1000
  if (s < 60) return 'przed chwilą'
  if (s < 3600) return rtf.format(-Math.round(s / 60), 'minute')
  if (s < 86400) return rtf.format(-Math.round(s / 3600), 'hour')
  return rtf.format(-Math.round(s / 86400), 'day')
}

export const SENTIMENT = {
  positive: 'Pozytywna',
  neutral: 'Neutralna',
  negative: 'Negatywna',
}

export function rsiZone(rsi) {
  if (rsi == null) return null
  if (rsi >= 70) return { key: 'high', text: 'Wykupienie' }
  if (rsi <= 30) return { key: 'low', text: 'Wyprzedanie' }
  return null
}

export const signedPercent = (value) =>
  value == null ? '—' : `${value > 0 ? '+' : value < 0 ? '−' : ''}${percent(value)}`

export const dateTime = (iso) =>
  new Date(iso).toLocaleString('pl-PL', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })
