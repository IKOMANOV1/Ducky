import { useEffect, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { useApp } from '../context.js'
import { dateTime } from '../format.js'
import { CoinIcon } from '../components/bits.jsx'
import QuickAlert from '../components/QuickAlert.jsx'
import NotificationItem from '../components/NotificationItem.jsx'

export default function Alerts() {
  const { user, openAuth, market } = useApp()
  const [alerts, setAlerts] = useState(null)
  const [notes, setNotes] = useState(null)
  const [symbol, setSymbol] = usePersisted('alerts.symbol', 'BTC', (v) => typeof v === 'string')

  const load = () => {
    api.alerts().then(setAlerts).catch(() => setAlerts([]))
    api.notifications().then(setNotes).catch(() => setNotes([]))
  }
  useEffect(() => { if (user) load() }, [user])

  if (!user) {
    return (
      <section className="page-head">
        <h1>Alerty</h1>
        <p className="lead">Zaloguj się, aby ustawiać powiadomienia o cenie, RSI i negatywnych wiadomościach.</p>
        <button className="btn btn-primary" onClick={openAuth}>Zaloguj się</button>
      </section>
    )
  }

  const coin = market?.coins.find((c) => c.symbol === symbol)
  const toggle = async (a) => { await api.toggleAlert(a.id, !a.active); load() }
  const remove = async (a) => { await api.deleteAlert(a.id); load() }

  return (
    <>
      <section className="page-head">
        <h1>Alerty</h1>
        <p className="lead">Każde powiadomienie zawiera kontekst: najnowsze wiadomości o monecie i to, jak rynek reagował wcześniej na podobne informacje. Warunki sprawdzane są co minutę.</p>
      </section>

      <div className="alerts-layout">
        <div>
          <label className="field">Kryptowaluta
            <select value={symbol} onChange={(e) => setSymbol(e.target.value)}>
              {(market?.coins || []).map((c) => <option key={c.symbol} value={c.symbol}>{c.name} ({c.symbol})</option>)}
            </select>
          </label>
          <QuickAlert symbol={symbol} price={coin?.price} key={symbol} />
          <button className="link" onClick={load}>Odśwież listę</button>
        </div>

        <div>
          <h2 className="h2">Twoje alerty</h2>
          {alerts?.length === 0 && <p className="empty">Nie masz jeszcze alertów.</p>}
          <ul className="alert-list">
            {alerts?.map((a) => (
              <li key={a.id} className={a.active ? '' : 'inactive'}>
                <CoinIcon symbol={a.symbol} size={22} />
                <div>
                  <strong>{a.symbol}: {a.kind_label}{a.kind !== 'negative_news' ? ` ${a.value.toLocaleString('pl-PL')}` : ''}</strong>
                  <span className="muted">{a.active ? 'Aktywny' : 'Wyłączony'}{a.last_triggered_at ? ` · ostatnio: ${dateTime(a.last_triggered_at)}` : ''}</span>
                </div>
                <button className="btn" onClick={() => toggle(a)}>{a.active ? 'Wyłącz' : 'Włącz'}</button>
                <button className="btn" onClick={() => remove(a)} aria-label={`Usuń alert ${a.symbol}`}>Usuń</button>
              </li>
            ))}
          </ul>

          <h2 className="h2">Historia powiadomień</h2>
          {notes?.length === 0 && <p className="empty">Żaden alert jeszcze się nie uruchomił.</p>}
          <ul className="notes">{notes?.map((n) => <NotificationItem key={n.id} n={n} />)}</ul>
        </div>
      </div>
    </>
  )
}
