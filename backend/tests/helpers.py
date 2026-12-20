"""Wspólne dane testowe: świece i wiadomości wstawiane bezpośrednio do bazy."""

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.models import Candle, Coin
from app.services.news import save_news

HOUR = 3_600_000
NOW_H = int(time.time() // 3600 * 3600 * 1000)


def coin(db, symbol: str) -> Coin:
    return db.scalar(select(Coin).where(Coin.symbol == symbol))


def add_candles(db, symbol: str, closes: list[float], volumes: list[float] | None = None,
                end: int = NOW_H, interval: str = "1h") -> list[int]:
    c = coin(db, symbol)
    n = len(closes)
    times = [end - (n - 1 - i) * HOUR for i in range(n)]
    for i, (t, p) in enumerate(zip(times, closes)):
        v = volumes[i] if volumes else 10.0
        db.add(Candle(coin_id=c.id, interval=interval, open_time=t, open=p, high=p, low=p, close=p, volume=v))
    db.commit()
    return times


def ms_to_dt(ms: int) -> datetime:
    return datetime.fromtimestamp(ms / 1000, timezone.utc)


def add_news(db, title: str, at_ms: int, source: str = "Test", url: str | None = None, summary: str = "") -> None:
    save_news(db, [{"source": source, "title": title, "url": url or f"https://example.com/{title[:20]}-{at_ms}",
                    "summary": summary, "published_at": ms_to_dt(at_ms)}])


def flat_then(n: int, base: float, changes: dict[int, float]) -> list[float]:
    """Szereg o stałej cenie z wybranymi skokami procentowymi w podanych indeksach."""
    out, p = [], base
    for i in range(n):
        if i in changes:
            p *= 1 + changes[i] / 100
        else:
            p *= 1 + (0.001 if i % 2 else -0.001)  # drobny szum
        out.append(p)
    return out


__all__ = ["HOUR", "NOW_H", "add_candles", "add_news", "coin", "flat_then", "ms_to_dt", "timedelta"]
