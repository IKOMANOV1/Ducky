import { useState } from 'react'
import { api } from '../api.js'

export default function AuthForm({ onLoggedIn }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      if (mode === 'register') await api.register(email, password)
      await api.login(email, password)
      onLoggedIn(await api.me())
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <form className="card auth" onSubmit={submit}>
      <h2>{mode === 'login' ? 'Logowanie' : 'Rejestracja'}</h2>
      <input type="email" placeholder="E-mail" value={email} onChange={(e) => setEmail(e.target.value)} required />
      <input type="password" placeholder="Hasło (min. 8 znaków)" value={password}
        onChange={(e) => setPassword(e.target.value)} minLength={8} required />
      {error && <p className="error">{error}</p>}
      <button type="submit">{mode === 'login' ? 'Zaloguj' : 'Załóż konto'}</button>
      <button type="button" className="link" onClick={() => setMode(mode === 'login' ? 'register' : 'login')}>
        {mode === 'login' ? 'Nie masz konta? Zarejestruj się' : 'Masz konto? Zaloguj się'}
      </button>
    </form>
  )
}
