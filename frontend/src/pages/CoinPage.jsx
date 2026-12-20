import { useEffect, useRef, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { useApp } from '../context.js'
import { compactUsd, dateTime, price, rsiZone, SENTIMENT } from '../format.js'
import { Change, CoinIcon, Star } from '../components/bits.jsx'
import CandleChart from '../components/charts/CandleChart.jsx'
import NewsList from '../components/NewsList.jsx'
import MemoryTable from '../components/MemoryTable.jsx'
import QuickAlert from '../components/QuickAlert.jsx'

const INTERVALS = [
  ['15m', '15 min', 500],
  ['1h', '1 h', 720],
  ['4h', '4 h', 540],
  ['1d', '1 dzień', 365],
]

export default function CoinPage({ symbol }) {
  const { market, watchlist, toggleWatch } = useApp()
  const coin = market?.coins.find((c) => c.symbol === symbol)
  const chartRef = useRef(null)
  const [interval, setTimeframe] = usePersisted('coin.interval', '1h', (v) => INTERVALS.some((i) => i[0] === v))
  const [candles, setCandles] = useState(null)
  const [moves, setMoves] = useState(null)
  const [memory, setMemory] = useState(null)
  const [news, setNews] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    setCandles(null)
    setError('')
    const limit = INTERVALS.find((i) => i[0] === interval)[2]
    api.candles(symbol, interval, limit)
      .then(setCandles)
      .catch((e) => { setError(e.message || 'Nie udało się pobrać wykresu'); setCandles([]) })
  }, [symbol, interval])

  useEffect(() => {
    setMoves(null); setNews(null); setMemory(null)
    api.moves(symbol).then((m) => setMoves(m.reverse())).catch(() => setMoves([]))
    api.news(symbol, 20).then(setNews).catch(() => setNews([]))
    api.coinMemory(symbol).then(setMemory).catch(() => setMemory([]))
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
          <Star active={watched} onClick={() => toggleWatch(symbol)} label={watched ? 'Przestań obserwować' : 'Obserwuj'} />
        </div>
        <div className="coin-price">
          <span className="big">{price(coin?.price)}</span>
          <Change value={coin?.change_24h} />
        </div>

        {coin?.pump && (
          <div className={`pump pump-${coin.pump.level}`} role="alert">
            <strong>{coin.pump.level === 'alert' ? 'Możliwe pompowanie' : 'Gwałtowny wzrost'}</strong>
            <p>{coin.pump.message}</p>
          </div>
        )}

        <dl className="facts">
          <div><dt>Zmiana 1 h</dt><dd><Change value={coin?.change_1h} /></dd></div>
          <div><dt>Zmiana 7 dni</dt><dd><Change value={coin?.change_7d} /></dd></div>
          <div><dt>Wolumen (24 h)</dt><dd>{compactUsd(coin?.volume_24h)}</dd></div>
          <div>
            <dt>RSI (14, 1 h)</dt>
            <dd>{coin?.rsi?.toFixed(1) ?? '—'} {zone && <span className={`rsi rsi-${zone.key}`}>{zone.text}</span>}</dd>
          </div>
          <div><dt>Wiadomości (6 h)</dt><dd>{coin?.news_6h ?? '—'}</dd></div>
        </dl>

        <QuickAlert symbol={symbol} price={coin?.price} />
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
        {candles === null && <div className="chart-loading">Ładowanie wykresu…</div>}
        <div hidden={candles === null}>
          <CandleChart ref={chartRef} candles={candles || []} moves={moves || []} />
        </div>

        <section className="section">
          <h2>Dlaczego to się rusza?</h2>
          <p className="lead">Istotne ruchy ceny z ostatnich 3 tygodni i wiadomości opublikowane tuż przed nimi lub w ich trakcie. Kliknij ruch, aby przybliżyć go na wykresie.</p>
          {moves === null && <p className="muted">Szukam ruchów…</p>}
          {moves?.length === 0 && <p className="empty">W tym okresie cena {coin?.name || symbol} nie wykonała ruchów nietypowych dla tej kryptowaluty.</p>}
          <ol className="moves">
            {moves?.map((m) => (
              <li key={m.t}>
                <button className="move-head" onClick={() => chartRef.current?.focus(m.t)}>
                  <Change value={m.change_pct} />
                  <span>{dateTime(m.t)}</span>
                  <span className="muted">{price(m.price_before)} → {price(m.price_after)}</span>
                </button>
                {m.news.length === 0 ? (
                  <p className="muted move-none">Brak wiadomości w tym oknie czasowym — ruch mógł wynikać z samego handlu (np. likwidacji pozycji).</p>
                ) : (
                  <ul className="move-news">
                    {m.news.map((n, i) => (
                      <li key={n.id}>
                        {i === 0 && <span className="likely">Najbardziej prawdopodobna przyczyna</span>}
                        <a href={n.url} target="_blank" rel="noreferrer">{n.title}</a>
                        <span className="muted"> · {n.source}, {dateTime(n.published_at)} · {SENTIMENT[n.sentiment_label]}{n.coin_specific ? '' : ' · wiadomość o całym rynku'}</span>
                      </li>
                    ))}
                  </ul>
                )}
              </li>
            ))}
          </ol>
        </section>

        <section className="section">
          <h2>Pamięć rynku: {coin?.name || symbol}</h2>
          <p className="lead">Jak cena {coin?.name || symbol} reagowała w przeszłości na wiadomości danego typu. Reakcja „na tle rynku” odejmuje ruch Bitcoina w tym samym czasie.</p>
          <MemoryTable rows={memory} emptyText="Za mało historii: pamięć buduje się z każdą pobraną wiadomością, dla której znamy już cenę po 24 godzinach." />
        </section>

        <section className="section">
          <h2>Wiadomości o {coin?.name || symbol}</h2>
          <NewsList items={news} emptyText={`Brak wiadomości o ${coin?.name || symbol} w pobranych kanałach.`} />
        </section>
      </section>
    </div>
  )
}

