import { useEffect, useRef, useState } from 'react'
import { api } from '../api.js'
import NotificationItem from './NotificationItem.jsx'

export default function NotificationBell() {
  const [notes, setNotes] = useState([])
  const [open, setOpen] = useState(false)
  const box = useRef(null)

  useEffect(() => {
    const load = () => api.notifications().then(setNotes).catch(() => {})
    load()
    const id = setInterval(load, 60_000)
    return () => clearInterval(id)
  }, [])

  useEffect(() => {
    const close = (e) => { if (open && box.current && !box.current.contains(e.target)) setOpen(false) }
    document.addEventListener('mousedown', close)
    return () => document.removeEventListener('mousedown', close)
  }, [open])

  const unread = notes.filter((n) => !n.read).length
  const toggle = async () => {
    setOpen(!open)
    if (!open && unread) {
      await api.readAll().catch(() => {})
      setTimeout(() => setNotes((ns) => ns.map((n) => ({ ...n, read: true }))), 1500)
    }
  }

  return (
    <div className="bell" ref={box}>
      <button className="btn btn-icon" onClick={toggle} aria-expanded={open}
        aria-label={unread ? `Powiadomienia: ${unread} nowe` : 'Powiadomienia'}>
        <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
          <path d="M6 16V11a6 6 0 1 1 12 0v5l1.5 2h-15zM10 20a2 2 0 0 0 4 0" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinejoin="round" />
        </svg>
        {unread > 0 && <span className="count">{unread > 9 ? '9+' : unread}</span>}
      </button>
      {open && (
        <div className="bell-panel">
          <div className="bell-head"><strong>Powiadomienia</strong><a href="#/alerts" onClick={() => setOpen(false)}>Zarządzaj alertami</a></div>
          {notes.length === 0 ? <p className="empty">Brak powiadomień. Ustaw alert na stronie kryptowaluty.</p> : (
            <ul className="notes">{notes.slice(0, 8).map((n) => <NotificationItem key={n.id} n={n} />)}</ul>
          )}
        </div>
      )}
    </div>
  )
}
