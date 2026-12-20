import { useEffect, useState } from 'react'
import { api } from '../api.js'
import PriceChart from '../components/PriceChart.jsx'
import RsiChart from '../components/RsiChart.jsx'

const INTERVALS = ['15m', '1h', '4h', '1d']

export default function Dashboard({ user }) {
  const [coins, setCoins] = useState([])
  const [symbol, setSymbol] = useState('BTC')
  const [interval, setTimeframe] = useState('1h')
  const [candles, setCandles] = useState([])
  const [watchlist, setWatchlist] = useState([])
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => { api.coins().then(setCoins).catch((e) => setError(e.message)) }, [])

  useEffect(() => {
    if (user) api.watchlist().then((w) => setWatchlist(w.map((c) => c.symbol))).catch(() => {})
    else setWatchlist([])
  }, [user])

  useEffect(() => {
    setLoading(true)
    setError('')
    api.candles(symbol, interval)
      .then(setCandles)
      .catch((e) => { setError(e.message); setCandles([]) })
      .finally(() => setLoading(false))
  }, [symbol, interval])

  const toggleWatch = async () => {
    if (watchlist.includes(symbol)) {
      await api.unwatch(symbol)
      setWatchlist(watchlist.filter((s) => s !== symbol))
    } else {
      await api.watch(symbol)
      setWatchlist([...watchlist, symbol])
    }
  }

  const last = candles.at(-1)
  const first = candles.at(0)
  const change = last && first ? ((last.c - first.c) / first.c) * 100 : null

  return (
    <main>
      <div className="toolbar">
        <div className="coins">
          {coins.map((c) => (
            <button key={c.symbol} className={c.symbol === symbol ? 'active' : ''} onClick={() => setSymbol(c.symbol)}>
              {watchlist.includes(c.symbol) ? '★ ' : ''}{c.symbol}
            </button>
          ))}
        </div>
        <select value={interval} onChange={(e) => setTimeframe(e.target.value)}>
          {INTERVALS.map((i) => <option key={i}>{i}</option>)}
        </select>
        {user && (
          <button onClick={toggleWatch}>
            {watchlist.includes(symbol) ? 'Usuń z obserwowanych' : 'Obserwuj'}
          </button>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      {last && (
        <section className="stats">
          <div className="card"><span className="muted">Cena</span><strong>{last.c.toLocaleString('pl-PL')} USDT</strong></div>
          <div className="card"><span className="muted">Zmiana w okresie</span>
            <strong className={change >= 0 ? 'up' : 'down'}>{change.toFixed(2)}%</strong></div>
          <div className="card"><span className="muted">RSI(14)</span><strong>{last.rsi ?? '—'}</strong></div>
        </section>
      )}

      <section className="card">
        {loading ? <p className="muted">Ładowanie…</p> : <PriceChart candles={candles} symbol={symbol} />}
      </section>
      <section className="card">
        <RsiChart candles={candles} />
      </section>
    </main>
  )
}
