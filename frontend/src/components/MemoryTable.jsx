import { Change } from './bits.jsx'

export default function MemoryTable({ rows, emptyText }) {
  if (!rows) return <p className="muted">Ładowanie…</p>
  const usable = rows.filter((r) => r.samples_24h > 0)
  if (usable.length === 0) return <p className="empty">{emptyText}</p>
  return (
    <div className="table-wrap">
      <table className="data">
        <thead>
          <tr>
            <th className="left">Typ wiadomości</th>
            <th>Wydarzenia</th>
            <th>Próba (24 h)</th>
            <th>Średnio po 1 h</th>
            <th>Średnio po 24 h</th>
            <th>Na tle rynku (24 h)</th>
            <th>Wzrosty</th>
          </tr>
        </thead>
        <tbody>
          {usable.map((r) => (
            <tr key={r.event_type}>
              <td className="left"><strong>{r.label}</strong></td>
              <td>{r.events}</td>
              <td>{r.samples_24h}{r.samples_24h < 5 && <span className="few" title="Mała próba — wynik orientacyjny">*</span>}</td>
              <td><Change value={r.avg_1h_pct} /></td>
              <td><Change value={r.avg_24h_pct} /></td>
              <td><Change value={r.avg_abnormal_24h_pct} /></td>
              <td>{r.share_up_24h_pct == null ? '—' : `${r.share_up_24h_pct.toLocaleString('pl-PL')}%`}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="footnote">* Mniej niż 5 obserwacji — wynik orientacyjny. Średnie nie są prognozą: pokazują typową reakcję w przeszłości.</p>
    </div>
  )
}
