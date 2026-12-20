import { useMemo, useState } from 'react'
import usePersisted from '../usePersisted.js'
import { api } from '../api.js'
import { useApp } from '../context.js'
import { dateTime, price } from '../format.js'
import { Change } from '../components/bits.jsx'
import LinesChart from '../components/charts/LinesChart.jsx'

const STRATEGIES = [
  ['rsi', 'RSI', 'Kupuje, gdy RSI spada poniżej progu dolnego, sprzedaje, gdy przekroczy górny.'],
  ['sma_cross', 'Przecięcie średnich', 'Kupuje, gdy szybka średnia przetnie wolną od dołu, sprzedaje przy przecięciu od góry.'],
  ['buy_hold', 'Kup i trzymaj', 'Kupuje na początku okresu i trzyma do końca — punkt odniesienia.'],
]

const PERIODS = [
  ['30 dni (świece 1 h)', '1h', 720],
  ['90 dni (świece 4 h)', '4h', 540],
  ['1 rok (świece 1 dzień)', '1d', 365],
  ['~2,7 roku (świece 1 dzień)', '1d', 1000],
]

export default function Simulator() {
  const { market } = useApp()
  const [form, setForm] = usePersisted('simulator.form', { symbol: 'BTC', strategy: 'rsi', period: 0, fee_pct: 0.1, initial: 1000,
    rsi_low: 30, rsi_high: 70, rsi_period: 14, sma_fast: 20, sma_slow: 50 },
    (v) => v && typeof v.symbol === 'string' && typeof v.strategy === 'string')
  const [result, setResult] = usePersisted('simulator.result', null, (v) => v === null || Array.isArray(v?.equity))
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const set = (k) => (e) => setForm((f) => ({ ...f, [k]: e.target.value }))
  const num = (v) => Number(String(v).replace(',', '.'))

  const run = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    const [, interval, limit] = PERIODS[form.period]
    const params = form.strategy === 'rsi'
      ? { rsi_low: num(form.rsi_low), rsi_high: num(form.rsi_high), rsi_period: num(form.rsi_period) }
      : form.strategy === 'sma_cross' ? { sma_fast: num(form.sma_fast), sma_slow: num(form.sma_slow) } : {}
    try {
      setResult(await api.backtest({ symbol: form.symbol, strategy: form.strategy, interval, limit,
        fee_pct: num(form.fee_pct), initial: num(form.initial), params }))
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  const series = useMemo(() => result && [
    { label: 'Strategia', color: '#2F5BEA', points: result.equity.map((p) => ({ t: p.t, value: p.strategy })) },
    { label: 'Kup i trzymaj', color: '#A6B0C3', dashed: true, width: 1.5, points: result.equity.map((p) => ({ t: p.t, value: p.buy_hold })) },
  ], [result])

  const beat = result && result.return_pct > result.buy_hold_return_pct

  return (
    <>
      <section className="page-head">
        <h1>Symulator strategii</h1>
        <p className="lead">Sprawdź, jak prosta strategia zachowałaby się na prawdziwych danych z przeszłości. Symulacja nie używa pieniędzy i nie przewiduje przyszłości.</p>
      </section>

      <div className="sim">
        <form className="sim-form" onSubmit={run}>
          <label>Kryptowaluta
            <select value={form.symbol} onChange={set('symbol')}>
              {(market?.coins || []).map((c) => <option key={c.symbol} value={c.symbol}>{c.name} ({c.symbol})</option>)}
            </select>
          </label>
          <fieldset className="radios">
            <legend>Strategia</legend>
            {STRATEGIES.map(([k, t, d]) => (
              <label key={k} className="radio-card">
                <input type="radio" name="strategy" checked={form.strategy === k} onChange={() => setForm((f) => ({ ...f, strategy: k }))} />
                <span><strong>{t}</strong><span className="muted">{d}</span></span>
              </label>
            ))}
          </fieldset>
          {form.strategy === 'rsi' && (
            <div className="grid3">
              <label>Kup poniżej<input inputMode="decimal" value={form.rsi_low} onChange={set('rsi_low')} /></label>
              <label>Sprzedaj powyżej<input inputMode="decimal" value={form.rsi_high} onChange={set('rsi_high')} /></label>
              <label>Okres RSI<input inputMode="numeric" value={form.rsi_period} onChange={set('rsi_period')} /></label>
            </div>
          )}
          {form.strategy === 'sma_cross' && (
            <div className="grid3">
              <label>Szybka średnia<input inputMode="numeric" value={form.sma_fast} onChange={set('sma_fast')} /></label>
              <label>Wolna średnia<input inputMode="numeric" value={form.sma_slow} onChange={set('sma_slow')} /></label>
            </div>
          )}
          <label>Okres
            <select value={form.period} onChange={(e) => setForm((f) => ({ ...f, period: Number(e.target.value) }))}>
              {PERIODS.map(([t], i) => <option key={t} value={i}>{t}</option>)}
            </select>
          </label>
          <div className="grid3">
            <label>Kapitał (USD)<input inputMode="decimal" value={form.initial} onChange={set('initial')} /></label>
            <label>Prowizja (%)<input inputMode="decimal" value={form.fee_pct} onChange={set('fee_pct')} /></label>
          </div>
          <button className="btn btn-primary" type="submit" disabled={busy}>{busy ? 'Liczę…' : 'Uruchom symulację'}</button>
          {error && <p className="error" role="alert">{error}</p>}
        </form>

        <div className="sim-result">
          {!result && <div className="placeholder">Wyniki pojawią się tutaj po uruchomieniu symulacji.</div>}
          {result && (
            <>
              <div className="kpis">
                <div><span className="muted">Wynik strategii</span><strong><Change value={result.return_pct} /></strong><span className="muted">{price(result.final_value)}</span></div>
                <div><span className="muted">Kup i trzymaj</span><strong><Change value={result.buy_hold_return_pct} /></strong></div>
                <div><span className="muted">Maks. obsunięcie</span><strong className="down">{result.max_drawdown_pct.toLocaleString('pl-PL')}%</strong></div>
                <div><span className="muted">Transakcje / trafne</span><strong>{result.trades_count} / {result.win_rate_pct == null ? '—' : `${result.win_rate_pct.toLocaleString('pl-PL')}%`}</strong></div>
              </div>
              <p className="verdict">{result.strategy === 'buy_hold'
                ? 'To punkt odniesienia dla pozostałych strategii.'
                : beat ? 'W tym okresie strategia wypadła lepiej niż samo trzymanie kryptowaluty.'
                  : 'W tym okresie samo trzymanie kryptowaluty dało lepszy wynik niż strategia.'}</p>
              <LinesChart series={series} unit="usd" height={320} />
              <h3 className="subhead">Transakcje</h3>
              {result.trades.length === 0 ? <p className="empty">Strategia nie wygenerowała żadnej transakcji w tym okresie.</p> : (
                <div className="table-wrap">
                  <table className="data">
                    <thead><tr><th className="left">Kupno</th><th>Cena kupna</th><th className="left">Sprzedaż</th><th>Cena sprzedaży</th><th>Wynik</th></tr></thead>
                    <tbody>
                      {result.trades.map((t) => (
                        <tr key={t.entry_t}>
                          <td className="left">{dateTime(t.entry_t)}</td>
                          <td>{price(t.entry_price)}</td>
                          <td className="left">{t.open ? 'pozycja otwarta' : dateTime(t.exit_t)}</td>
                          <td>{price(t.exit_price)}</td>
                          <td><Change value={t.return_pct} /></td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </>
  )
}
