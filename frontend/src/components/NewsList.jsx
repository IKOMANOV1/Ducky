import { SENTIMENT, timeAgo } from '../format.js'

export default function NewsList({ items, emptyText, compact = false }) {
  if (!items) return <p className="muted">Ładowanie wiadomości…</p>
  if (items.length === 0) return <p className="empty">{emptyText}</p>
  return (
    <ul className={`news ${compact ? 'news-compact' : ''}`}>
      {items.map((n) => (
        <li key={n.id}>
          <a href={n.url} target="_blank" rel="noreferrer" className="news-title">{n.title}</a>
          {!compact && n.summary && <p className="news-summary">{n.summary}</p>}
          <div className="news-meta">
            <span className={`sentiment s-${n.sentiment_label}`}>{SENTIMENT[n.sentiment_label]}</span>
            <span>{n.source}</span>
            <span>{timeAgo(n.published_at)}</span>
            {n.coins.map((c) => <a key={c} href={`#/coin/${c}`} className="tag">{c}</a>)}
          </div>
        </li>
      ))}
    </ul>
  )
}
