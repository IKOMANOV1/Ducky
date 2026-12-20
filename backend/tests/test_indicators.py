import math

import pandas as pd

from app.services.indicators import rsi, sma


def test_rsi_only_gains_is_100():
    values = rsi(pd.Series(range(1, 31), dtype=float))
    assert values.iloc[-1] == 100


def test_rsi_only_losses_is_0():
    values = rsi(pd.Series(range(30, 0, -1), dtype=float))
    assert values.iloc[-1] == 0


def test_rsi_flat_is_50():
    values = rsi(pd.Series([10.0] * 30))
    assert values.iloc[-1] == 50


def test_rsi_first_values_are_nan_and_range_is_valid():
    prices = pd.Series([44, 44.3, 44.1, 44.2, 43.6, 44.3, 44.8, 45.1, 45.4, 45.8,
                        46.1, 45.9, 46.2, 45.6, 46.3, 46.3, 46.0, 46.4, 46.2, 45.6], dtype=float)
    values = rsi(prices, period=14)
    assert all(math.isnan(v) for v in values.iloc[:14])
    assert values.iloc[14:].between(0, 100).all()


def test_sma():
    assert sma(pd.Series([1, 2, 3, 4], dtype=float), 2).tolist()[1:] == [1.5, 2.5, 3.5]
