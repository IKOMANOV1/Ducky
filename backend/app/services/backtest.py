"""Symulator strategii (backtest) na danych historycznych — bez prawdziwych pieniędzy.

Założenia modelu: tylko pozycje długie, cały kapitał w jednej transakcji, transakcja po cenie
zamknięcia świecy, na której pojawił się sygnał, prowizja procentowa od każdej transakcji.
Wynik porównywany jest ze strategią „kup i trzymaj”.
"""

import pandas as pd

from app.services.indicators import rsi, sma

STRATEGIES = {
    "rsi": "RSI: kup poniżej progu dolnego, sprzedaj powyżej górnego",
    "sma_cross": "Przecięcie średnich: kup, gdy szybka przetnie wolną od dołu, sprzedaj odwrotnie",
    "buy_hold": "Kup i trzymaj",
}


def _signals(closes: pd.Series, strategy: str, p: dict) -> list[int]:
    """+1 = kup, -1 = sprzedaj, 0 = nic (dla każdej świecy)."""
    n = len(closes)
    sig = [0] * n
    if strategy == "buy_hold":
        if n:
            sig[0] = 1
        return sig
    if strategy == "rsi":
        values = rsi(closes, int(p.get("rsi_period", 14)))
        low, high = float(p.get("rsi_low", 30)), float(p.get("rsi_high", 70))
        for i, v in enumerate(values):
            if pd.isna(v):
                continue
            sig[i] = 1 if v < low else -1 if v > high else 0
        return sig
    if strategy == "sma_cross":
        fast, slow = sma(closes, int(p.get("sma_fast", 20))), sma(closes, int(p.get("sma_slow", 50)))
        for i in range(1, n):
            if pd.isna(slow.iloc[i - 1]):
                continue
            above_now, above_before = fast.iloc[i] > slow.iloc[i], fast.iloc[i - 1] > slow.iloc[i - 1]
            sig[i] = 1 if above_now and not above_before else -1 if above_before and not above_now else 0
        return sig
    raise ValueError(f"Nieznana strategia: {strategy}")


def max_drawdown(values: list[float]) -> float:
    peak, worst = values[0], 0.0
    for v in values:
        peak = max(peak, v)
        worst = min(worst, v / peak - 1)
    return worst


def run_backtest(times: list[int], closes_list: list[float], strategy: str, params: dict,
                 fee_pct: float = 0.1, initial: float = 1000.0) -> dict:
    if len(closes_list) < 2:
        raise ValueError("Za mało danych do symulacji")
    closes = pd.Series(closes_list, dtype=float)
    signals = _signals(closes, strategy, params)
    fee = fee_pct / 100

    cash, units, entry = initial, 0.0, None
    equity, trades = [], []
    for i, (t, price) in enumerate(zip(times, closes_list)):
        if signals[i] == 1 and units == 0:
            units = cash * (1 - fee) / price
            entry = {"entry_t": t, "entry_price": price, "entry_value": cash}
            cash = 0.0
        elif signals[i] == -1 and units > 0:
            cash = units * price * (1 - fee)
            trades.append({**entry, "exit_t": t, "exit_price": price,
                           "return_pct": round((cash / entry["entry_value"] - 1) * 100, 2), "open": False})
            units, entry = 0.0, None
        equity.append(cash + units * price)

    if units > 0:
        value = units * closes_list[-1]
        trades.append({**entry, "exit_t": times[-1], "exit_price": closes_list[-1],
                       "return_pct": round((value / entry["entry_value"] - 1) * 100, 2), "open": True})

    hold = [initial * (1 - fee) * p / closes_list[0] for p in closes_list]
    closed = [t for t in trades if not t["open"]]
    step = max(1, len(times) // 500)
    idx = list(range(0, len(times), step))
    if idx[-1] != len(times) - 1:
        idx.append(len(times) - 1)
    return {
        "strategy": strategy,
        "params": params,
        "initial": initial,
        "final_value": round(equity[-1], 2),
        "return_pct": round((equity[-1] / initial - 1) * 100, 2),
        "buy_hold_return_pct": round((hold[-1] / initial - 1) * 100, 2),
        "max_drawdown_pct": round(max_drawdown(equity) * 100, 2),
        "buy_hold_max_drawdown_pct": round(max_drawdown(hold) * 100, 2),
        "trades_count": len(closed),
        "win_rate_pct": round(sum(1 for t in closed if t["return_pct"] > 0) / len(closed) * 100, 1) if closed else None,
        "trades": trades,
        "equity": [{"t": times[i], "strategy": round(equity[i], 2), "buy_hold": round(hold[i], 2)} for i in idx],
    }
