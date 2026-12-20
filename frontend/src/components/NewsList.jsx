import { useState } from 'react'
import { SENTIMENT, signedPercent, timeAgo } from '../format.js'
import { useApp } from '../context.js'
import ReportDialog from './ReportDialog.jsx'

export default function NewsList({ items, emptyText, compact = false }) {
  const { user, openAuth } = useApp()
  const [reporting, setReporting] = useState(null)
  const [reported, setReported] = useState([])

  if (!items) return <p className="muted">Ładowanie wiadomości…</p>
  if (items.length === 0) return <p className="empty">{emptyText}</p>
  return (
    <>
      <ul className={`news ${compact ? 'news-compact' : ''}`}>
        {items.map((n) => (
          <li key={n.id}>
            <a href={n.url} target="_blank" rel="noreferrer" className="news-title">{n.title}</a>
            {!compact && n.summary && <p className="news-summary">{n.summary}</p>}
            <div className="news-meta">
              <span className={`sentiment s-${n.sentiment_label}`}>{SENTIMENT[n.sentiment_label]}</span>
              {n.event_label && <span className="event">{n.event_label}</span>}
              <span>{n.source}{n.related?.length ? ` i ${n.related.length} ${n.related.length === 1 ? 'inne źródło' : 'inne źródła'}` : ''}</span>
              <span>{timeAgo(n.published_at)}</span>
              {n.coins.map((c) => <a key={c} href={`#/coin/${c}`} className="tag">{c}</a>)}
              <button className="link quiet" disabled={reported.includes(n.id)}
                onClick={() => (user ? setReporting(n) : openAuth())}>
                {reported.includes(n.id) ? 'Zgłoszono' : 'Zgłoś'}
              </button>
            </div>
            {n.memory && (
              <p className="memory-line">
                Historycznie po wiadomościach typu „{n.event_label}”: {signedPercent(n.memory.avg_24h_pct)} w 24 h
                {' '}(na tle rynku {signedPercent(n.memory.avg_abnormal_24h_pct)}, próba: {n.memory.samples_24h})
              </p>
            )}
            {!compact && n.related?.length > 0 && (
              <details className="related">
                <summary>Pozostałe źródła o tym wydarzeniu</summary>
                <ul>{n.related.map((r) => <li key={r.id}><a href={r.url} target="_blank" rel="noreferrer">{r.source}: {r.title}</a></li>)}</ul>
              </details>
            )}
          </li>
        ))}
      </ul>
      <ReportDialog news={reporting} onClose={() => setReporting(null)}
        onDone={(id) => { setReported((r) => [...r, id]); setReporting(null) }} />
    </>
  )
}
