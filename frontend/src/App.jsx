import { useEffect, useState } from 'react'
import { api, setToken } from './api.js'
import Dashboard from './pages/Dashboard.jsx'
import AuthForm from './pages/AuthForm.jsx'

export default function App() {
  const [user, setUser] = useState(null)
  const [showAuth, setShowAuth] = useState(false)

  useEffect(() => {
    api.me().then(setUser).catch(() => setToken(null))
  }, [])

  const logout = () => {
    setToken(null)
    setUser(null)
  }

  return (
    <div className="app">
      <header className="topbar">
        <h1>🦆 Ducky</h1>
        <span className="tagline">monitor rynku kryptowalut</span>
        <div className="spacer" />
        {user ? (
          <>
            <span className="muted">{user.email} · {user.role}</span>
            <button onClick={logout}>Wyloguj</button>
          </>
        ) : (
          <button onClick={() => setShowAuth(!showAuth)}>Zaloguj się</button>
        )}
      </header>

      {showAuth && !user && (
        <AuthForm onLoggedIn={(u) => { setUser(u); setShowAuth(false) }} />
      )}

      <Dashboard user={user} />

      <footer className="muted">
        Ducky prezentuje dane i wiadomości. Nie jest doradztwem inwestycyjnym.
      </footer>
    </div>
  )
}
