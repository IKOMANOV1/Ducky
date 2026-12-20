import { useEffect, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { compactUsd, price } from '../format.js'
import { Change, CoinIcon, Rsi, Sparkline, Star } from '../components/bits.jsx'
import NewsList from '../components/NewsList.jsx'
import { useApp } from '../context.js'

export default function Market({ query }) {
  const { market, watchlist, toggleWatch: onToggleWatch } = useApp()
  const [onlyWatched, setOnlyWatched] = usePersisted('market.onlyWatched', false, (v) => typeof v === 'boolean')
  const [news, setNews] = useState(null)

  useEffect(() => {
    const load = () => api.news(null, 12).then(setNews).catch(() => setNews([]))
    load()
    const id = setInterval(load, 120_000)
    return () => clearInterval(id)
  }, [])

  const q = query.trim().toLowerCase()
  const rows = (market?.coins || [])
    .filter((c) => !q || c.symbol.toLowerCase().includes(q) || c.name.toLowerCase().includes(q))
    .filter((c) => !onlyWatched || watchlist.includes(c.symbol))

  return (
    <>
      <section className="page-head">
        <h1>Kursy kryptowalut</h1>
        <p className="lead">Ceny, zmiany i RSI z giełdy Binance, aktualizowane co minutę. Obok ceny widzisz wiadomości, które mogą wyjaśniać ruch.</p>
      </section>

      <div className="tabs" role="tablist">
        <button role="tab" aria-selected={!onlyWatched} className={!onlyWatched ? 'active' : ''} onClick={() => setOnlyWatched(false)}>Wszystkie</button>
        <button role="tab" aria-selected={onlyWatched} className={onlyWatched ? 'active' : ''} onClick={() => setOnlyWatched(true)}>Obserwowane</button>
      </div>

      <div className="table-wrap">
        <table className="market">
          <thead>
            <tr>
              <th className="col-star"><span className="sr-only">Obserwuj</span></th>
              <th className="col-rank hide-sm">#</th>
              <th className="col-name">Nazwa</th>
              <th>Cena</th>
              <th className="hide-sm">1 h</th>
              <th>24 h</th>
              <th className="hide-sm">7 dni</th>
              <th className="hide-md">Wolumen (24 h)</th>
              <th title="Relative Strength Index z 14 świec godzinowych">RSI</th>
              <th className="hide-sm">Ostatnie 7 dni</th>
            </tr>
          </thead>
          <tbody>
            {!market && Array.from({ length: 8 }, (_, i) => (
              <tr key={i} className="skeleton"><td colSpan={10}><span /></td></tr>
            ))}
            {rows.map((c) => (
              <tr key={c.symbol} onClick={() => { location.hash = `#/coin/${c.symbol}` }}>
                <td className="col-star" onClick={(e) => e.stopPropagation()}>
                  <Star active={watchlist.includes(c.symbol)} onClick={() => onToggleWatch(c.symbol)}
                    label={watchlist.includes(c.symbol) ? `Przestań obserwować ${c.name}` : `Obserwuj ${c.name}`} />
                </td>
                <td className="col-rank muted hide-sm">{c.rank}</td>
                <td className="col-name">
                  <a href={`#/coin/${c.symbol}`} className="coin-cell" onClick={(e) => e.stopPropagation()}>
                    <CoinIcon symbol={c.symbol} />
                    <strong>{c.name}</strong>
                    <span className="muted sym">{c.symbol}</span>
                  </a>
                  {c.pump && (
                    <span className={`pump-badge pump-${c.pump.level}`} title={c.pump.message}>
                      {c.pump.level === 'alert' ? 'Możliwy pump' : 'Gwałtowny wzrost'}
                    </span>
                  )}
                </td>
                <td className="num">{price(c.price)}</td>
                <td className="num hide-sm"><Change value={c.change_1h} /></td>
                <td className="num"><Change value={c.change_24h} /></td>
                <td className="num hide-sm"><Change value={c.change_7d} /></td>
                <td className="num hide-md">{compactUsd(c.volume_24h)}</td>
                <td className="num"><Rsi value={c.rsi} /></td>
                <td className="hide-sm"><Sparkline points={c.sparkline} /></td>
              </tr>
            ))}
          </tbody>
        </table>
        {market && rows.length === 0 && (
          <p className="empty">
            {onlyWatched ? 'Nie obserwujesz jeszcze żadnej kryptowaluty. Kliknij gwiazdkę przy nazwie, aby ją dodać.' : `Brak wyników dla „${query}”.`}
          </p>
        )}
      </div>
      <p className="footnote">RSI powyżej 70 oznacza strefę wykupienia, poniżej 30 — wyprzedania. Ranking według wolumenu obrotu z 24 godzin.</p>

      <section className="section">
        <h2>Najnowsze wiadomości</h2>
        <NewsList items={news} emptyText="Wiadomości pojawią się po pierwszym pobraniu kanałów RSS — zwykle w ciągu minuty od uruchomienia." />
      </section>
    </>
  )
}
