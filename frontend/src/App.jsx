import { useCallback, useEffect, useMemo, useState } from 'react'
import { api, setToken } from './api.js'
import { AppContext, can } from './context.js'
import { Logo } from './components/bits.jsx'
import AuthDialog from './components/AuthDialog.jsx'
import NotificationBell from './components/NotificationBell.jsx'
import Market from './pages/Market.jsx'
import CoinPage from './pages/CoinPage.jsx'
import Compare from './pages/Compare.jsx'
import Simulator from './pages/Simulator.jsx'
import Analytics from './pages/Analytics.jsx'
import Alerts from './pages/Alerts.jsx'
import Panel from './pages/Panel.jsx'

// Routing na podstawie adresu po znaku #: #/, #/coin/BTC, #/compare, #/simulator, #/analytics, #/alerts, #/panel
function parseRoute() {
  const coin = location.hash.match(/^#\/coin\/([A-Za-z0-9]+)/)
  if (coin) return { page: 'coin', symbol: coin[1].toUpperCase() }
  const page = location.hash.replace(/^#\/?/, '').split('/')[0]
  return { page: ['compare', 'simulator', 'analytics', 'alerts', 'panel'].includes(page) ? page : 'market' }
}

function useRoute() {
  const [route, setRoute] = useState(parseRoute)
  useEffect(() => {
    const onHash = () => { setRoute(parseRoute()); window.scrollTo(0, 0) }
    window.addEventListener('hashchange', onHash)
    return () => window.removeEventListener('hashchange', onHash)
  }, [])
  return route
}

const NAV = [
  ['market', '#/', 'Rynek'],
  ['compare', '#/compare', 'Porównanie'],
  ['simulator', '#/simulator', 'Symulator'],
  ['analytics', '#/analytics', 'Analizy'],
]

const mood = (v) => (v == null ? '—' : v >= 0.15 ? 'pozytywny' : v <= -0.15 ? 'negatywny' : 'neutralny')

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

  const ctx = useMemo(() => ({
    user, market, watchlist, toggleWatch, openAuth: () => setAuthOpen(true),
  }), [user, market, watchlist, toggleWatch])

  const logout = () => { setToken(null); setUser(null); if (['alerts', 'panel'].includes(route.page)) location.hash = '#/' }
  const stats = market?.stats
  const isStaff = can(user, 'news.moderate') || can(user, 'users.block')
  const current = route.page === 'coin' ? 'market' : route.page

  let page
  if (route.page === 'coin') page = <CoinPage symbol={route.symbol} key={route.symbol} />
  else if (route.page === 'compare') page = <Compare />
  else if (route.page === 'simulator') page = <Simulator />
  else if (route.page === 'analytics') page = <Analytics />
  else if (route.page === 'alerts') page = <Alerts />
  else if (route.page === 'panel') page = user ? <Panel /> : <p className="empty">Zaloguj się, aby otworzyć panel.</p>
  else page = <Market query={query} />

  return (
    <AppContext.Provider value={ctx}>
      <header className="header">
        <div className="container header-row">
          <Logo />
          <nav className="nav" aria-label="Główne">
            {NAV.map(([key, href, label]) => <a key={key} href={href} className={current === key ? 'current' : ''}>{label}</a>)}
            {user && <a href="#/alerts" className={current === 'alerts' ? 'current' : ''}>Alerty</a>}
            {isStaff && <a href="#/panel" className={current === 'panel' ? 'current' : ''}>Panel</a>}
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
              <NotificationBell />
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
              {mood(stats?.sentiment_24h)}</b></span>
            {market?.coins.some((c) => c.pump) && (
              <span>Ostrzeżenia o pompowaniu: <b className="down">{market.coins.filter((c) => c.pump).length}</b></span>
            )}
          </div>
        </div>
      </header>

      <main className="container">
        {marketError && <p className="error banner" role="alert">Nie udało się pobrać danych rynku: {marketError}</p>}
        {page}
      </main>

      <footer className="footer">
        <div className="container">
          Ducky — projekt inżynierski, Uniwersytet Śląski. Dane mają charakter informacyjny i nie są poradą inwestycyjną.
          Wykresy: <a href="https://www.tradingview.com/lightweight-charts/" target="_blank" rel="noreferrer">TradingView Lightweight Charts</a>.
        </div>
      </footer>

      <AuthDialog open={authOpen} onClose={() => setAuthOpen(false)}
        onLoggedIn={(u) => { setUser(u); setAuthOpen(false) }} />
    </AppContext.Provider>
  )
}
