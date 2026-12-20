"""Porównanie kryptowalut: znormalizowane stopy zwrotu, zmienność, obsunięcie kapitału i korelacje."""

import math

import pandas as pd

from app.services.backtest import max_drawdown
from app.services.indicators import rsi

PERIODS_PER_YEAR = {"15m": 35040, "1h": 8760, "4h": 2190, "1d": 365}
INTERVAL_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}


def _num(value, digits: int):
    """Liczba gotowa do JSON: NaN i nieskończoność zamieniane na None."""
    if value is None:
        return None
    value = float(value)
    return None if math.isnan(value) or math.isinf(value) else round(value, digits)


def compare_series(data: dict[str, tuple[list[int], list[float]]], interval: str) -> dict:
    """data: symbol -> (czasy, ceny zamknięcia).

    Kryptowaluty bez aktualnych danych (pusty szereg albo ostatnia świeca wyraźnie starsza niż
    u pozostałych) są pomijane i zwracane w `missing`, zamiast psuć całe porównanie.
    Pozostałe szeregi są wyrównywane do wspólnej osi czasu; luki wypełnia ostatnia znana cena.
    """
    step = INTERVAL_MS.get(interval, 3_600_000)
    present = {s: pd.Series(c, index=t, dtype=float) for s, (t, c) in data.items() if t}
    missing = [s for s in data if s not in present]
    if present:
        newest = max(s.index.max() for s in present.values())
        for sym in list(present):
            if present[sym].index.max() < newest - 2 * step:
                missing.append(sym)
                del present[sym]

    empty = {"series": [], "metrics": [], "correlation": [], "points": 0, "missing": missing}
    if len(present) < 2:
        return empty

    df = pd.DataFrame(present).sort_index().ffill()
    start = max(s.index.min() for s in present.values())  # od chwili, gdy dane mają wszystkie monety
    df = df.loc[start:].dropna()
    if len(df) < 2:
        return empty

    returns = df.pct_change().dropna()
    per_year = PERIODS_PER_YEAR.get(interval, 8760)
    series, metrics = [], []
    for sym in df.columns:
        col = df[sym]
        base = col.iloc[0]
        series.append({"symbol": sym, "points": [{"t": int(t), "pct": _num((v / base - 1) * 100, 3)} for t, v in col.items()]})
        r = returns[sym]
        last_rsi = rsi(col).iloc[-1] if len(col) > 15 else None
        metrics.append({
            "symbol": sym,
            "return_pct": _num((col.iloc[-1] / base - 1) * 100, 2),
            "volatility_annual_pct": _num(r.std() * math.sqrt(per_year) * 100, 1) if len(r) > 1 else None,
            "max_drawdown_pct": _num(max_drawdown(col.tolist()) * 100, 2),
            "best_period_pct": _num(r.max() * 100, 2) if len(r) else None,
            "worst_period_pct": _num(r.min() * 100, 2) if len(r) else None,
            "rsi": _num(last_rsi, 1),
        })
    corr = returns.corr() if len(returns) > 2 else None
    correlation = [
        {"a": a, "b": b, "value": None if corr is None else _num(corr.loc[a, b], 2)}
        for a in df.columns for b in df.columns
    ]
    return {"series": series, "metrics": metrics, "correlation": correlation, "points": len(df), "missing": missing}
