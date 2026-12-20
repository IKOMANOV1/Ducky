import { useEffect, useState } from 'react'
import { api } from '../api.js'
import { compactUsd, price, rsiZone } from '../format.js'
import { Change, CoinIcon, Star } from '../components/bits.jsx'
import PriceChart from '../components/PriceChart.jsx'
import RsiChart from '../components/RsiChart.jsx'
import NewsList from '../components/NewsList.jsx'

const INTERVALS = [
  ['15m', '15 min'],
  ['1h', '1 h'],
  ['4h', '4 h'],
  ['1d', '1 dzień'],
]

export default function CoinPage({ symbol, market, watchlist, onToggleWatch }) {
  const coin = market?.coins.find((c) => c.symbol === symbol)
  const [interval, setTimeframe] = useState('1h')
  const [candles, setCandles] = useState(null)
  const [news, setNews] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setCandles(null)
    setError('')
    api.candles(symbol, interval).then(setCandles).catch((e) => { setError(e.message); setCandles([]) })
  }, [symbol, interval])

  useEffect(() => {
    setNews(null)
    api.news(symbol, 20).then(setNews).catch(() => setNews([]))
  }, [symbol])

  if (market && !coin) {
    return <p className="empty">Nie monitorujemy kryptowaluty {symbol}. <a href="#/">Wróć do listy</a>.</p>
  }

  const zone = rsiZone(coin?.rsi)
  const watched = watchlist.includes(symbol)

  return (
    <div className="coin-page">
      <nav className="crumbs" aria-label="Ścieżka">
        <a href="#/">Kryptowaluty</a> <span aria-hidden="true">›</span> <span>{coin?.name || symbol}</span>
      </nav>

      <aside className="coin-side">
        <div className="coin-title">
          <CoinIcon symbol={symbol} size={32} />
          <h1>{coin?.name || symbol}</h1>
          <span className="badge">{symbol}</span>
          <Star active={watched} onClick={() => onToggleWatch(symbol)} label={watched ? 'Przestań obserwować' : 'Obserwuj'} />
        </div>
        <div className="coin-price">
          <span className="big">{price(coin?.price)}</span>
          <Change value={coin?.change_24h} />
        </div>

        <dl className="facts">
          <div><dt>Zmiana 1 h</dt><dd><Change value={coin?.change_1h} /></dd></div>
          <div><dt>Zmiana 7 dni</dt><dd><Change value={coin?.change_7d} /></dd></div>
          <div><dt>Wolumen (24 h)</dt><dd>{compactUsd(coin?.volume_24h)}</dd></div>
          <div>
            <dt>RSI (14, 1 h)</dt>
            <dd>{coin?.rsi?.toFixed(1) ?? '—'} {zone && <span className={`rsi rsi-${zone.key}`}>{zone.text}</span>}</dd>
          </div>
        </dl>
        <p className="footnote">Dane: Binance, para {symbol}/USDT. Ducky nie udziela porad inwestycyjnych.</p>
      </aside>

      <section className="coin-main">
        <div className="chart-head">
          <h2>Wykres ceny</h2>
          <div className="segmented" role="tablist" aria-label="Interwał świec">
            {INTERVALS.map(([key, text]) => (
              <button key={key} role="tab" aria-selected={interval === key} className={interval === key ? 'active' : ''}
                onClick={() => setTimeframe(key)}>{text}</button>
            ))}
          </div>
        </div>
        {error && <p className="error" role="alert">{error}</p>}
        <div className="chart-box">
          {candles === null ? <div className="chart-loading">Ładowanie wykresu…</div> : <PriceChart candles={candles} symbol={symbol} />}
        </div>
        <h3 className="subhead">RSI (14)</h3>
        <div className="chart-box rsi-box">{candles && <RsiChart candles={candles} />}</div>

        <section className="section">
          <h2>Wiadomości o {coin?.name || symbol}</h2>
          <NewsList items={news} emptyText={`Brak wiadomości o ${coin?.name || symbol} w pobranych kanałach.`} />
        </section>
      </section>
    </div>
  )
}
