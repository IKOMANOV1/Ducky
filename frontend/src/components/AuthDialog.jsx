import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'

export default function AuthDialog({ open, onClose, onLoggedIn }) {
  const ref = useRef(null)
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    const d = ref.current
    if (!d) return
    if (open && !d.open) d.showModal()
    if (!open && d.open) d.close()
  }, [open])

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (mode === 'register') await api.register(email, password)
      await api.login(email, password)
      onLoggedIn(await api.me())
      setPassword('')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const isLogin = mode === 'login'
  return (
    <dialog ref={ref} className="dialog" onClose={onClose} onClick={(e) => e.target === ref.current && onClose()}>
      <form onSubmit={submit}>
        <h2>{isLogin ? 'Zaloguj się' : 'Załóż konto'}</h2>
        <p className="muted">Konto pozwala obserwować wybrane kryptowaluty i ustawiać alerty.</p>
        <label>E-mail
          <input type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </label>
        <label>Hasło
          <input type="password" autoComplete={isLogin ? 'current-password' : 'new-password'} minLength={8}
            value={password} onChange={(e) => setPassword(e.target.value)} required />
        </label>
        {!isLogin && <p className="hint">Co najmniej 8 znaków.</p>}
        {error && <p className="error" role="alert">{error}</p>}
        <button className="btn btn-primary" type="submit" disabled={busy}>{isLogin ? 'Zaloguj się' : 'Załóż konto'}</button>
        <p className="switch">
          {isLogin ? 'Nie masz konta?' : 'Masz już konto?'}{' '}
          <button type="button" className="link" onClick={() => { setMode(isLogin ? 'register' : 'login'); setError('') }}>
            {isLogin ? 'Załóż konto' : 'Zaloguj się'}
          </button>
        </p>
      </form>
    </dialog>
  )
}
