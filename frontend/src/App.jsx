import { useCallback, useEffect, useState } from 'react'
import { api, setToken } from './api.js'
import { Logo } from './components/bits.jsx'
import AuthDialog from './components/AuthDialog.jsx'
import Market from './pages/Market.jsx'
import CoinPage from './pages/CoinPage.jsx'

// Prosty routing na podstawie adresu po znaku #: #/ i #/coin/BTC
function useRoute() {
  const parse = () => {
    const m = location.hash.match(/^#\/coin\/([A-Za-z0-9]+)/)
    return m ? { page: 'coin', symbol: m[1].toUpperCase() } : { page: 'market' }
  }
  const [route, setRoute] = useState(parse)
  useEffect(() => {
    const onHash = () => { setRoute(parse()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  return route
}

const SENTIMENT_WORD = (v) => (v == null ? '—' : v >= 0.15 ? 'pozytywny' : v <= -0.15 ? 'negatywny' : 'neutralny')

export default function App() {
  const route = useRoute()
  const [user, setUser] = useState(null)
  const [authOpen, setAuthOpen] = useState(false)
  const [market, setMarket] = useState(null)
  const [marketError, setMarketError] = useState('')
  const [watchlist, setWatchlist] = useState([])
  const [query, setQuery] = useState('')

  useEffect(() => { api.me().then(setUser).catch(() => setToken(null)) }, [])

  useEffect(() => {
    const load = () => api.market()
      .then((m) => { setMarket(m); setMarketError('') })
      .catch((e) => setMarketError(e.message))
    load()
    const id = setInterval(load, 60_000)
    return () => clearInterval(id)
  }, [])

  useEffect(() => {
    if (user) api.watchlist().then((w) => setWatchlist(w.map((c) => c.symbol))).catch(() => {})
    else setWatchlist([])
  }, [user])

  const toggleWatch = useCallback(async (symbol) => {
    if (!user) { setAuthOpen(true); return }
    if (watchlist.includes(symbol)) {
      await api.unwatch(symbol)
      setWatchlist((w) => w.filter((s) => s !== symbol))
    } else {
      await api.watch(symbol)
      setWatchlist((w) => [...w, symbol])
    }
  }, [user, watchlist])

  const logout = () => { setToken(null); setUser(null) }
  const stats = market?.stats

  return (
    <>
      <header className="header">
        <div className="container header-row">
          <Logo />
          <nav className="nav">
            <a href="#/" className={route.page === 'market' ? 'current' : ''}>Rynek</a>
          </nav>
          <div className="grow" />
          <label className="search">
            <span className="sr-only">Szukaj kryptowaluty</span>
            <svg width="16" height="16" viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="11" cy="11" r="6.5" fill="none" stroke="currentColor" strokeWidth="2" />
              <path d="M16 16l4.5 4.5" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />
            </svg>
            <input type="search" placeholder="Szukaj" value={query}
              onChange={(e) => { setQuery(e.target.value); if (route.page !== 'market') location.hash = '#/' }} />
          </label>
          {user ? (
            <div className="user">
              <span className="user-mail" title={`Rola: ${user.role}`}>{user.email}</span>
              <button className="btn" onClick={logout}>Wyloguj</button>
            </div>
          ) : (
            <button className="btn btn-primary" onClick={() => setAuthOpen(true)}>Zaloguj się</button>
          )}
        </div>
        <div className="stats-bar">
          <div className="container">
            <span>Kryptowaluty: <b>{market?.coins.length ?? '—'}</b></span>
            <span>Wiadomości (24 h): <b>{stats?.news_24h ?? '—'}</b></span>
            <span>Nastrój wiadomości (24 h): <b className={stats?.sentiment_24h >= 0.15 ? 'up' : stats?.sentiment_24h <= -0.15 ? 'down' : ''}>
              {SENTIMENT_WORD(stats?.sentiment_24h)}</b></span>
          </div>
        </div>
      </header>

      <main className="container">
        {marketError && <p className="error banner" role="alert">Nie udało się pobrać danych rynku: {marketError}</p>}
        {route.page === 'coin'
          ? <CoinPage symbol={route.symbol} market={market} watchlist={watchlist} onToggleWatch={toggleWatch} />
          : <Market market={market} query={query} watchlist={watchlist} onToggleWatch={toggleWatch} />}
      </main>

      <footer className="footer">
        <div className="container">
          Ducky — projekt inżynierski, Uniwersytet Śląski. Prezentowane dane mają charakter informacyjny i nie są poradą inwestycyjną.
        </div>
      </footer>

      <AuthDialog open={authOpen} onClose={() => setAuthOpen(false)}
        onLoggedIn={(u) => { setUser(u); setAuthOpen(false) }} />
    </>
  )
}
