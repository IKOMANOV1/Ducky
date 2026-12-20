"""Porównanie kryptowalut: znormalizowane stopy zwrotu, zmienność, obsunięcie kapitału i korelacje."""

import math

import pandas as pd

from app.services.backtest import max_drawdown
from app.services.indicators import rsi

PERIODS_PER_YEAR = {"15m": 35040, "1h": 8760, "4h": 2190, "1d": 365}


def compare_series(data: dict[str, tuple[list[int], list[float]]], interval: str) -> dict:
    """data: symbol -> (czasy, ceny zamknięcia). Wszystkie szeregi przycinane są do wspólnych znaczników czasu."""
    frames = {s: pd.Series(c, index=t, dtype=float) for s, (t, c) in data.items() if t}
    if not frames:
        return {"series": [], "metrics": [], "correlation": []}
    df = pd.DataFrame(frames).dropna()
    returns = df.pct_change().dropna()
    per_year = PERIODS_PER_YEAR.get(interval, 8760)

    series, metrics = [], []
    for sym in df.columns:
        col = df[sym]
        base = col.iloc[0]
        series.append({"symbol": sym, "points": [{"t": int(t), "pct": round((v / base - 1) * 100, 3)} for t, v in col.items()]})
        r = returns[sym]
        last_rsi = rsi(col).iloc[-1] if len(col) > 15 else float("nan")
        metrics.append({
            "symbol": sym,
            "return_pct": round((col.iloc[-1] / base - 1) * 100, 2),
            "volatility_annual_pct": round(float(r.std()) * math.sqrt(per_year) * 100, 1) if len(r) > 1 else None,
            "max_drawdown_pct": round(max_drawdown(col.tolist()) * 100, 2),
            "best_period_pct": round(float(r.max()) * 100, 2) if len(r) else None,
            "worst_period_pct": round(float(r.min()) * 100, 2) if len(r) else None,
            "rsi": None if pd.isna(last_rsi) else round(float(last_rsi), 1),
        })
    corr = returns.corr() if len(returns) > 2 else None
    correlation = [
        {"a": a, "b": b, "value": None if corr is None or pd.isna(corr.loc[a, b]) else round(float(corr.loc[a, b]), 2)}
        for a in df.columns for b in df.columns
    ]
    return {"series": series, "metrics": metrics, "correlation": correlation, "points": len(df)}
