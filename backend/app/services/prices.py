"""Pobieranie świec cenowych z publicznego API Binance i zapis do bazy."""

import time

import httpx
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.config import settings
from app.models import Candle, Coin

INTERVAL_MS = {"15m": 900_000, "1h": 3_600_000, "4h": 14_400_000, "1d": 86_400_000}
ALLOWED_INTERVALS = set(INTERVAL_MS)


def fetch_klines(pair: str, interval: str = "1h", limit: int = 500) -> list[dict]:
    """Zwraca listę świec w postaci słowników (czas w ms UTC)."""
    url = f"{settings.binance_base_url}/api/v3/klines"
    resp = httpx.get(url, params={"symbol": pair, "interval": interval, "limit": limit}, timeout=15)
    resp.raise_for_status()
    return [
        {
            "open_time": int(k[0]),
            "open": float(k[1]),
            "high": float(k[2]),
            "low": float(k[3]),
            "close": float(k[4]),
            "volume": float(k[5]),
        }
        for k in resp.json()
    ]


def save_candles(db: Session, coin: Coin, interval: str, rows: list[dict]) -> int:
    """Zapisuje świece; istniejące (ta sama moneta, interwał, czas) są aktualizowane."""
    if not rows:
        return 0
    values = [{"coin_id": coin.id, "interval": interval, **r} for r in rows]
    if db.bind.dialect.name == "postgresql":
        stmt = pg_insert(Candle).values(values)
        stmt = stmt.on_conflict_do_update(
            index_elements=["coin_id", "interval", "open_time"],
            set_={c: stmt.excluded[c] for c in ("open", "high", "low", "close", "volume")},
        )
        db.execute(stmt)
    else:  # SQLite w testach
        known = set(
            db.scalars(
                select(Candle.open_time).where(Candle.coin_id == coin.id, Candle.interval == interval)
            )
        )
        db.add_all(Candle(**v) for v in values if v["open_time"] not in known)
    db.commit()
    return len(values)


def sync_coin(db: Session, coin: Coin, interval: str = "1h", limit: int = 500) -> int:
    return save_candles(db, coin, interval, fetch_klines(coin.pair, interval, limit))


def ensure_candles(db: Session, coin: Coin, interval: str, min_count: int = 100, history: int = 500) -> None:
    """Dociąga świece, gdy jest ich za mało albo ostatnia jest starsza niż dwa interwały."""
    count, last = db.execute(
        select(func.count(Candle.id), func.max(Candle.open_time))
        .where(Candle.coin_id == coin.id, Candle.interval == interval)
    ).one()
    now_ms = int(time.time() * 1000)
    if count < min_count:
        sync_coin(db, coin, interval, history)
    elif last is None or now_ms - last > 2 * INTERVAL_MS[interval]:
        missing = (now_ms - last) // INTERVAL_MS[interval] + 2
        sync_coin(db, coin, interval, int(min(1000, max(missing, 3))))
