"""Przegląd rynku liczony ze świec godzinowych zapisanych w bazie."""

import logging

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Candle, Coin
from app.services.indicators import rsi
from app.services.prices import sync_coin

log = logging.getLogger(__name__)

HOURS_7D = 168
SPARK_POINTS = 42  # 7 dni co 4 godziny


def _pct(now: float, before: float | None) -> float | None:
    if before in (None, 0):
        return None
    return round((now / before - 1) * 100, 2)


def coin_overview(closes: list[float], volumes: list[float]) -> dict:
    """Cena, zmiany 1h/24h/7d, wolumen 24h (w USDT), RSI(14) i dane do mini-wykresu."""
    last = closes[-1]

    def back(h: int) -> float | None:
        return closes[-1 - h] if len(closes) > h else None

    spark = closes[-(HOURS_7D + 1):]
    step = max(1, len(spark) // SPARK_POINTS)
    rsi_last = rsi(pd.Series(closes, dtype=float)).iloc[-1]
    return {
        "price": last,
        "change_1h": _pct(last, back(1)),
        "change_24h": _pct(last, back(24)),
        "change_7d": _pct(last, back(HOURS_7D)),
        "volume_24h": round(sum(c * v for c, v in zip(closes[-24:], volumes[-24:])), 2),
        "rsi": None if pd.isna(rsi_last) else round(float(rsi_last), 2),
        "sparkline": spark[::step] + ([spark[-1]] if (len(spark) - 1) % step else []),
    }


def market_overview(db: Session) -> list[dict]:
    rows = []
    for coin in db.scalars(select(Coin).order_by(Coin.id)):
        count = db.scalar(select(func.count()).where(Candle.coin_id == coin.id, Candle.interval == "1h"))
        if count < 30:
            try:
                sync_coin(db, coin, "1h", 200)
            except Exception as exc:
                log.warning("Brak danych dla %s: %s", coin.symbol, exc)
                db.rollback()
                continue
        q = (select(Candle.close, Candle.volume)
             .where(Candle.coin_id == coin.id, Candle.interval == "1h")
             .order_by(Candle.open_time.desc()).limit(HOURS_7D + 30))
        data = list(reversed(db.execute(q).all()))
        if not data:
            continue
        overview = coin_overview([d.close for d in data], [d.volume for d in data])
        rows.append({"symbol": coin.symbol, "name": coin.name, **overview})
    # Ranking według wolumenu obrotu z ostatnich 24 godzin.
    rows.sort(key=lambda r: r["volume_24h"], reverse=True)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows
