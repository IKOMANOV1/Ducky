"""Wskaźniki analizy technicznej liczone na pandas.

RSI liczony jest metodą J. Wellesa Wildera (1978): średnie zysków i strat
wygładzane są wykładniczo ze współczynnikiem alfa = 1 / okres.
"""

import pandas as pd


def rsi(close: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index w zakresie 0–100. Pierwsze `period` wartości to NaN."""
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False, min_periods=period).mean()

    rs = avg_gain / avg_loss
    result = 100 - 100 / (1 + rs)
    # Same wzrosty (strata = 0) -> RSI = 100; brak ruchu -> 50.
    result = result.where(avg_loss != 0, 100.0)
    result = result.where(~((avg_gain == 0) & (avg_loss == 0)), 50.0)
    result.iloc[:period] = float("nan")
    return result


def sma(close: pd.Series, window: int) -> pd.Series:
    """Prosta średnia krocząca."""
    return close.rolling(window=window, min_periods=window).mean()
