import { SENTIMENT, signedPercent, timeAgo } from '../format.js'

export default function NotificationItem({ n }) {
  const ctx = n.context || {}
  return (
    <li className={`note ${n.read ? '' : 'unread'}`}>
      <div className="note-head">
        <a href={`#/coin/${n.symbol}`}><strong>{n.title}</strong></a>
        <span className="muted">{timeAgo(n.created_at)}</span>
      </div>
      {n.body && <p>{n.body}</p>}
      {ctx.news?.length > 0 && (
        <ul className="note-news">
          {ctx.news.map((x) => (
            <li key={x.url}><a href={x.url} target="_blank" rel="noreferrer">{x.title}</a> <span className="muted">· {x.source} · {SENTIMENT[x.sentiment_label]}</span></li>
          ))}
        </ul>
      )}
      {ctx.memory && (
        <p className="memory-line">Po wiadomościach typu „{ctx.memory.label}” cena zmieniała się średnio o {signedPercent(ctx.memory.avg_24h_pct)} w 24 h (próba: {ctx.memory.samples_24h}).</p>
      )}
    </li>
  )
}
