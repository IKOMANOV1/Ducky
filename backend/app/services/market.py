"""Przegląd rynku liczony ze świec godzinowych zapisanych w bazie."""

import logging
from datetime import datetime, timedelta, timezone

import pandas as pd
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Candle, Coin, News, news_coins
from app.services.indicators import rsi
from app.services.prices import sync_coin
from app.services.pump import detect_pump
from app.settings_store import get_setting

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


def _news_counts(db: Session, hours: int) -> dict[int, int]:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    q = (select(news_coins.c.coin_id, func.count())
         .join(News, News.id == news_coins.c.news_id)
         .where(News.published_at >= since, News.hidden.is_(False))
         .group_by(news_coins.c.coin_id))
    return dict(db.execute(q).all())


def market_overview(db: Session) -> list[dict]:
    rows = []
    news_6h = _news_counts(db, 6)
    pump_change, pump_volume = get_setting(db, "pump_change_pct"), get_setting(db, "pump_volume_x")
    for coin in db.scalars(select(Coin).order_by(Coin.id)):
        count = db.scalar(select(func.count()).where(Candle.coin_id == coin.id, Candle.interval == "1h"))
        if count < 30:
            try:
                sync_coin(db, coin, "1h", 1000)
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
        closes, volumes = [d.close for d in data], [d.volume for d in data]
        overview = coin_overview(closes, volumes)
        overview["pump"] = detect_pump(closes, volumes, news_6h.get(coin.id, 0), pump_change, pump_volume)
        overview["news_6h"] = news_6h.get(coin.id, 0)
        rows.append({"symbol": coin.symbol, "name": coin.name, **overview})
    # Ranking według wolumenu obrotu z ostatnich 24 godzin.
    rows.sort(key=lambda r: r["volume_24h"], reverse=True)
    for i, r in enumerate(rows, 1):
        r["rank"] = i
    return rows
