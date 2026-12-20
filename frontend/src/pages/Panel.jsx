import { useEffect, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { can, useApp } from '../context.js'
import { dateTime } from '../format.js'

const ROLE_LABELS = { user: 'Użytkownik', moderator: 'Moderator', admin: 'Administrator', superadmin: 'Superadministrator' }
const ROLE_LEVEL = { user: 10, moderator: 20, admin: 30, superadmin: 40 }

function Reports() {
  const [items, setItems] = useState(null)
  const [msg, setMsg] = useState('')
  const load = () => api.admin.reports().then(setItems).catch((e) => setMsg(e.message))
  useEffect(() => { load() }, [])
  const act = async (r, action) => {
    let coins = []
    if (action === 'set_coins') {
      const answer = prompt('Podaj symbole kryptowalut oddzielone przecinkami (puste = żadna):', r.news.coins.join(', '))
      if (answer === null) return
      coins = answer.split(',').map((s) => s.trim()).filter(Boolean)
    }
    await api.admin.resolve(r.id, action, coins)
    load()
  }
  if (!items) return <p className="muted">{msg || 'Ładowanie…'}</p>
  if (items.length === 0) return <p className="empty">Brak otwartych zgłoszeń.</p>
  return (
    <ul className="reports">
      {items.map((r) => (
        <li key={r.id}>
          <a href={r.news.url} target="_blank" rel="noreferrer"><strong>{r.news.title}</strong></a>
          <p className="muted">{r.news.source} · przypisane: {r.news.coins.join(', ') || 'brak'} · zgłosił(a) {r.reporter}, {dateTime(r.created_at)}</p>
          <p><span className="sentiment s-negative">{r.reason_label}</span> {r.comment}</p>
          <div className="row">
            <button className="btn" onClick={() => act(r, 'hide')}>Ukryj wiadomość</button>
            <button className="btn" onClick={() => act(r, 'set_coins')}>Popraw kryptowaluty</button>
            <button className="btn" onClick={() => act(r, 'dismiss')}>Odrzuć zgłoszenie</button>
          </div>
        </li>
      ))}
    </ul>
  )
}

function Users() {
  const { user } = useApp()
  const [items, setItems] = useState(null)
  const [msg, setMsg] = useState('')
  const load = () => api.admin.users().then(setItems).catch((e) => setMsg(e.message))
  useEffect(() => { load() }, [])
  const wrap = (fn) => async (...args) => { setMsg(''); try { await fn(...args); load() } catch (e) { setMsg(e.message) } }
  const setRole = wrap((u, role) => api.admin.setRole(u.id, role))
  const block = wrap((u) => {
    const h = prompt(`Na ile godzin zablokować ${u.email}?`, '24')
    return h ? api.admin.block(u.id, Number(h)) : null
  })
  if (!items) return <p className="muted">{msg || 'Ładowanie…'}</p>
  const assignable = Object.keys(ROLE_LEVEL).filter((r) => ROLE_LEVEL[r] < user.level)
  return (
    <>
      {msg && <p className="error" role="alert">{msg}</p>}
      <div className="table-wrap">
        <table className="data">
          <thead><tr><th className="left">E-mail</th><th className="left">Rola</th><th className="left">Status</th><th className="left">Od</th><th /></tr></thead>
          <tbody>
            {items.map((u) => {
              const manageable = user.level > u.level
              const blocked = u.blocked_until && new Date(u.blocked_until) > new Date()
              return (
                <tr key={u.id}>
                  <td className="left">{u.email}</td>
                  <td className="left">
                    {can(user, 'users.manage') && manageable ? (
                      <select value={u.role} onChange={(e) => setRole(u, e.target.value)} aria-label={`Rola ${u.email}`}>
                        {assignable.map((r) => <option key={r} value={r}>{ROLE_LABELS[r]}</option>)}
                      </select>
                    ) : ROLE_LABELS[u.role]}
                  </td>
                  <td className="left">{blocked ? <span className="down">Zablokowany do {dateTime(u.blocked_until)}</span> : 'Aktywny'}</td>
                  <td className="left">{dateTime(u.created_at)}</td>
                  <td>{manageable && <button className="btn" onClick={() => block(u)}>Zablokuj</button>}</td>
                </tr>
              )
            })}
          </tbody>
        </table>
      </div>
      <p className="footnote">Możesz zarządzać tylko kontami o niższej roli niż Twoja i nadawać tylko niższe role.</p>
    </>
  )
}

function Sources() {
  const [items, setItems] = useState(null)
  const [name, setName] = useState('')
  const [url, setUrl] = useState('')
  const [msg, setMsg] = useState('')
  const load = () => api.admin.sources().then(setItems)
  useEffect(() => { load() }, [])
  const add = async (e) => {
    e.preventDefault()
    try { await api.admin.addSource(name, url); setName(''); setUrl(''); setMsg(''); load() } catch (err) { setMsg(err.message) }
  }
  return (
    <>
      <ul className="sources">
        {items?.map((s) => (
          <li key={s.id}>
            <label><input type="checkbox" checked={s.enabled} onChange={async () => { await api.admin.toggleSource(s.id, !s.enabled); load() }} /> <strong>{s.name}</strong></label>
            <span className="muted">{s.url}</span>
          </li>
        ))}
      </ul>
      <form className="inline-form" onSubmit={add}>
        <input placeholder="Nazwa" value={name} onChange={(e) => setName(e.target.value)} required />
        <input placeholder="Adres kanału RSS" type="url" value={url} onChange={(e) => setUrl(e.target.value)} required />
        <button className="btn btn-primary">Dodaj źródło</button>
      </form>
      {msg && <p className="error" role="alert">{msg}</p>}
    </>
  )
}

function Settings() {
  const [items, setItems] = useState(null)
  const [draft, setDraft] = useState({})
  const [saved, setSaved] = useState('')
  useEffect(() => { api.admin.settings().then(setItems) }, [])
  const save = async (key) => {
    await api.admin.setSetting(key, Number(String(draft[key]).replace(',', '.')))
    setItems(await api.admin.settings())
    setSaved(key)
  }
  return (
    <ul className="settings">
      {items?.map((s) => (
        <li key={s.key}>
          <div><strong>{s.description}</strong><span className="muted">Domyślnie: {s.default}</span></div>
          <input inputMode="decimal" value={draft[s.key] ?? s.value} onChange={(e) => setDraft({ ...draft, [s.key]: e.target.value })} aria-label={s.description} />
          <button className="btn" onClick={() => save(s.key)}>{saved === s.key ? 'Zapisano' : 'Zapisz'}</button>
        </li>
      ))}
    </ul>
  )
}

function Audit() {
  const [items, setItems] = useState(null)
  useEffect(() => { api.admin.audit().then(setItems) }, [])
  return (
    <div className="table-wrap">
      <table className="data">
        <thead><tr><th className="left">Kiedy</th><th className="left">Kto (id)</th><th className="left">Działanie</th><th className="left">Obiekt</th><th className="left">Szczegóły</th></tr></thead>
        <tbody>
          {items?.map((a) => (
            <tr key={a.id}><td className="left">{dateTime(a.created_at)}</td><td className="left">{a.actor_id}</td><td className="left">{a.action}</td><td className="left">{a.target}</td><td className="left">{a.details}</td></tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

export default function Panel() {
  const { user } = useApp()
  const tabs = [
    ['reports', 'Zgłoszenia', 'news.moderate', Reports],
    ['users', 'Użytkownicy', 'users.block', Users],
    ['sources', 'Źródła wiadomości', 'sources.manage', Sources],
    ['settings', 'Parametry detektorów', 'sources.manage', Settings],
    ['audit', 'Dziennik działań', 'audit.read', Audit],
  ].filter(([, , perm]) => can(user, perm))
  const [tab, setTab] = usePersisted('panel.tab', tabs[0]?.[0], (v) => tabs.some((t) => t[0] === v))

  if (!tabs.length) return <p className="empty">Panel jest dostępny dla moderatorów i administratorów.</p>
  const Current = tabs.find((t) => t[0] === tab)?.[3] || tabs[0][3]
  return (
    <>
      <section className="page-head">
        <h1>Panel {user.level >= 30 ? 'administratora' : 'moderatora'}</h1>
      </section>
      <div className="tabs" role="tablist">
        {tabs.map(([key, label]) => (
          <button key={key} role="tab" aria-selected={tab === key} className={tab === key ? 'active' : ''} onClick={() => setTab(key)}>{label}</button>
        ))}
      </div>
      <div className="panel-body"><Current /></div>
    </>
  )
}
