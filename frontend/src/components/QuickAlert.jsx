import { useEffect, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { useApp } from '../context.js'

const KINDS = [
  ['price_above', 'Cena powyżej (USD)'],
  ['price_below', 'Cena poniżej (USD)'],
  ['change_24h', 'Zmiana 24 h o co najmniej (%)'],
  ['rsi_above', 'RSI powyżej'],
  ['rsi_below', 'RSI poniżej'],
  ['negative_news', 'Każda negatywna wiadomość'],
]

export default function QuickAlert({ symbol, price }) {
  const { user, openAuth } = useApp()
  const [kind, setKind] = usePersisted('alert.kind', 'price_above', (v) => KINDS.some((k) => k[0] === v))
  const [value, setValue] = useState('')
  const [msg, setMsg] = useState('')

  // Proponowany próg: ±5% od bieżącej ceny, zaokrąglony do czytelnej liczby.
  const suggest = (p) => String(p >= 100 ? Math.round(p) : p >= 1 ? Number(p.toFixed(2)) : Number(p.toPrecision(3)))

  useEffect(() => {
    setMsg('')
    if (kind === 'price_above' && price) setValue(suggest(price * 1.05))
    else if (kind === 'price_below' && price) setValue(suggest(price * 0.95))
    else if (kind === 'change_24h') setValue('5')
    else if (kind === 'rsi_above') setValue('70')
    else if (kind === 'rsi_below') setValue('30')
  }, [kind, symbol, price])

  const submit = async (e) => {
    e.preventDefault()
    if (!user) { openAuth(); return }
    try {
      await api.createAlert({ symbol, kind, value: kind === 'negative_news' ? 0 : Number(String(value).replace(',', '.')) })
      setMsg('Alert ustawiony. Powiadomienie pojawi się pod dzwonkiem w nagłówku.')
    } catch (err) {
      setMsg(err.message)
    }
  }

  return (
    <form className="quick-alert" onSubmit={submit}>
      <h3>Powiadom mnie</h3>
      <select value={kind} onChange={(e) => setKind(e.target.value)} aria-label="Warunek alertu">
        {KINDS.map(([k, t]) => <option key={k} value={k}>{t}</option>)}
      </select>
      {kind !== 'negative_news' && (
        <input inputMode="decimal" value={value} onChange={(e) => setValue(e.target.value)} aria-label="Próg" required />
      )}
      <button className="btn btn-primary" type="submit">Ustaw alert</button>
      {msg && <p className="hint" role="status">{msg}</p>}
    </form>
  )
}
