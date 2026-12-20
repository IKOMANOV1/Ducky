import { useEffect, useState } from 'react'
import { api } from '../api.js'
import MemoryTable from '../components/MemoryTable.jsx'

export default function Analytics() {
  const [memory, setMemory] = useState(null)
  const [sources, setSources] = useState(null)

  useEffect(() => {
    api.memory().then(setMemory).catch(() => setMemory([]))
    api.sources().then(setSources).catch(() => setSources([]))
  }, [])

  return (
    <>
      <section className="page-head">
        <h1>Analizy wiadomości</h1>
        <p className="lead">Jak rynek reaguje na różne rodzaje informacji i którym źródłom warto ufać. Statystyki rosną z każdą godziną działania aplikacji.</p>
      </section>

      <section className="section">
        <h2>Pamięć rynku</h2>
        <p className="lead">Średnia zmiana ceny kryptowaluty po wiadomości danego typu, liczona dla wszystkich monitorowanych monet. Kolumna „na tle rynku” odejmuje ruch Bitcoina w tym samym czasie (metoda event study).</p>
        <MemoryTable rows={memory} emptyText="Brak danych: pamięć rynku powstaje, gdy od publikacji wiadomości minie 24 godziny." />
      </section>

      <section className="section">
        <h2>Wiarygodność źródeł</h2>
        <p className="lead">Trafność to odsetek wiadomości o wyraźnym wydźwięku, po których cena w ciągu 24 godzin poszła w tym samym kierunku. Ranking pokazujemy od 5 takich wiadomości.</p>
        {!sources ? <p className="muted">Ładowanie…</p> : (
          <div className="table-wrap">
            <table className="data">
              <thead>
                <tr>
                  <th className="left">Źródło</th>
                  <th>Wiadomości</th>
                  <th>Ocenione</th>
                  <th>Trafność</th>
                  <th>Średni ruch po wiadomości (24 h)</th>
                </tr>
              </thead>
              <tbody>
                {sources.map((s) => (
                  <tr key={s.source}>
                    <td className="left"><strong>{s.source}</strong></td>
                    <td>{s.news_total}</td>
                    <td>{s.samples}</td>
                    <td>{s.hit_rate_pct == null ? <span className="muted">za mało danych</span> : (
                      <span className="meter"><span className="track"><span style={{ width: `${s.hit_rate_pct}%` }} /></span>{s.hit_rate_pct.toLocaleString('pl-PL')}%</span>
                    )}</td>
                    <td>{s.avg_move_24h_pct == null ? '—' : `${s.avg_move_24h_pct.toLocaleString('pl-PL')}%`}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </section>
    </>
  )
}
