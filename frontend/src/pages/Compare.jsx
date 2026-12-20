import { useEffect, useMemo, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { useApp } from '../context.js'
import { CoinIcon, Change } from '../components/bits.jsx'
import LinesChart from '../components/charts/LinesChart.jsx'
import { COLORS } from '../components/charts/lw.js'

const PERIODS = [
  ['24 h', '1h', 24],
  ['7 dni', '1h', 168],
  ['30 dni', '4h', 180],
  ['90 dni', '1d', 90],
  ['1 rok', '1d', 365],
]

function corrColor(v) {
  if (v == null) return 'transparent'
  const a = Math.min(1, Math.abs(v))
  return v >= 0 ? `rgba(47, 91, 234, ${0.08 + a * 0.55})` : `rgba(234, 57, 67, ${0.08 + a * 0.55})`
}

export default function Compare() {
  const { market } = useApp()
  const [selected, setSelected] = usePersisted('compare.coins', ['BTC', 'ETH', 'SOL'], (v) => Array.isArray(v) && v.length <= 6)
  const [period, setPeriod] = usePersisted('compare.period', 1, (v) => Number.isInteger(v) && v >= 0 && v < PERIODS.length)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    if (selected.length < 2) { setData(null); return }
    const [, interval, limit] = PERIODS[period]
    setError('')
    let cancelled = false  // przy szybkim klikaniu liczy się tylko ostatnia odpowiedź
    api.compare(selected, interval, limit)
      .then((d) => { if (!cancelled) setData(d) })
      .catch((e) => { if (!cancelled) setError(e.message) })
    return () => { cancelled = true }
  }, [selected, period])

  const toggle = (sym) => setSelected((s) => (s.includes(sym) ? s.filter((x) => x !== sym) : s.length >= 6 ? s : [...s, sym]))

  const colorOf = (sym) => COLORS.series[selected.indexOf(sym) % COLORS.series.length]
  const series = useMemo(() => data?.series.length > 0 && data.series.map((s) => ({
    label: s.symbol, color: colorOf(s.symbol), points: s.points.map((p) => ({ t: p.t, value: p.pct })),
  })), [data]) // eslint-disable-line react-hooks/exhaustive-deps

  const corr = Object.fromEntries((data?.correlation || []).map((c) => [`${c.a}-${c.b}`, c.value]))
  const syms = data?.metrics.map((m) => m.symbol) || []

  return (
    <>
      <section className="page-head">
        <h1>Porównanie kryptowalut</h1>
        <p className="lead">Wybierz od 2 do 6 kryptowalut. Wykres pokazuje zmianę ceny w procentach od początku okresu, więc monety o różnych cenach da się porównać na jednej osi.</p>
      </section>

      <div className="picker" role="group" aria-label="Kryptowaluty do porównania">
        {(market?.coins || []).map((c) => (
          <button key={c.symbol} className={`chip ${selected.includes(c.symbol) ? 'on' : ''}`} onClick={() => toggle(c.symbol)}
            aria-pressed={selected.includes(c.symbol)}
            style={selected.includes(c.symbol) ? { borderColor: colorOf(c.symbol) } : undefined}>
            <CoinIcon symbol={c.symbol} size={18} /> {c.symbol}
          </button>
        ))}
      </div>

      <div className="chart-head">
        <h2>Zmiana ceny</h2>
        <div className="segmented" role="tablist" aria-label="Okres">
          {PERIODS.map(([label], i) => (
            <button key={label} role="tab" aria-selected={period === i} className={period === i ? 'active' : ''} onClick={() => setPeriod(i)}>{label}</button>
          ))}
        </div>
      </div>
      {error && <p className="error" role="alert">{error}</p>}
      {data?.missing?.length > 0 && (
        <p className="notice" role="status">
          Brak aktualnych danych z giełdy dla: {data.missing.join(', ')} — {data.missing.length === 1 ? 'tę kryptowalutę pominięto' : 'te kryptowaluty pominięto'} w porównaniu. Spróbuj ponownie za kilka minut.
        </p>
      )}
      {data && data.series.length === 0 && selected.length >= 2 && <p className="empty">Za mało wspólnych danych, aby porównać wybrane kryptowaluty w tym okresie.</p>}
      {selected.length < 2 && <p className="empty">Zaznacz co najmniej dwie kryptowaluty.</p>}
      {series && <LinesChart series={series} unit="pct" />}

      {data && (
        <>
          <section className="section">
            <h2>Wskaźniki w wybranym okresie</h2>
            <div className="table-wrap">
              <table className="data">
                <thead>
                  <tr>
                    <th className="left">Kryptowaluta</th>
                    <th>Zmiana</th>
                    <th title="Odchylenie standardowe zmian, przeliczone na rok">Zmienność roczna</th>
                    <th title="Największy spadek od szczytu w okresie">Maks. obsunięcie</th>
                    <th>Najlepsza świeca</th>
                    <th>Najgorsza świeca</th>
                    <th>RSI</th>
                  </tr>
                </thead>
                <tbody>
                  {data.metrics.map((m) => (
                    <tr key={m.symbol}>
                      <td className="left"><span className="legend-dot" style={{ background: colorOf(m.symbol) }} /><a href={`#/coin/${m.symbol}`}><strong>{m.symbol}</strong></a></td>
                      <td><Change value={m.return_pct} /></td>
                      <td>{m.volatility_annual_pct == null ? '—' : `${m.volatility_annual_pct.toLocaleString('pl-PL')}%`}</td>
                      <td className="down">{m.max_drawdown_pct.toLocaleString('pl-PL')}%</td>
                      <td><Change value={m.best_period_pct} /></td>
                      <td><Change value={m.worst_period_pct} /></td>
                      <td>{m.rsi ?? '—'}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="section">
            <h2>Korelacja zmian cen</h2>
            <p className="lead">1 oznacza, że kryptowaluty poruszają się identycznie, 0 — niezależnie, wartości ujemne — w przeciwnych kierunkach. Niska korelacja to lepsza dywersyfikacja.</p>
            <table className="corr">
              <thead><tr><th />{syms.map((s) => <th key={s}>{s}</th>)}</tr></thead>
              <tbody>
                {syms.map((a) => (
                  <tr key={a}>
                    <th>{a}</th>
                    {syms.map((b) => {
                      const v = corr[`${a}-${b}`]
                      return <td key={b} style={{ background: corrColor(v) }}>{v == null ? '—' : v.toLocaleString('pl-PL', { minimumFractionDigits: 2 })}</td>
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        </>
      )}
    </>
  )
}
