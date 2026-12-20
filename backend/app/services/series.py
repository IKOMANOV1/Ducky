"""Pomocnicze operacje na szeregach cen zapisanych w bazie."""

from bisect import bisect_left, bisect_right
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Candle

HOUR_MS = 3_600_000


@dataclass
class Series:
    times: list[int]
    closes: list[float]
    volumes: list[float]

    def index_at(self, t_ms: int) -> int | None:
        """Indeks pierwszej świecy rozpoczynającej się nie wcześniej niż t_ms."""
        i = bisect_left(self.times, t_ms)
        return i if i < len(self.times) else None

    def close_at(self, t_ms: int) -> float | None:
        i = self.index_at(t_ms)
        return self.closes[i] if i is not None else None

    def index_containing(self, t_ms: int) -> int | None:
        """Indeks świecy godzinowej, w której trwaniu wypada chwila t_ms."""
        i = bisect_right(self.times, t_ms) - 1
        if i < 0 or t_ms - self.times[i] >= HOUR_MS:
            return None
        return i

    def return_between(self, t_from: int, t_to: int) -> float | None:
        """Stopa zwrotu od zamknięcia świecy zawierającej t_from do zamknięcia świecy zawierającej t_to."""
        i, j = self.index_containing(t_from), self.index_containing(t_to)
        if i is None or j is None or j <= i:
            return None
        return self.closes[j] / self.closes[i] - 1


def load_series(db: Session, coin_id: int, interval: str = "1h", limit: int | None = None) -> Series:
    q = (select(Candle.open_time, Candle.close, Candle.volume)
         .where(Candle.coin_id == coin_id, Candle.interval == interval)
         .order_by(Candle.open_time.desc()))
    if limit:
        q = q.limit(limit)
    rows = list(reversed(db.execute(q).all()))
    return Series([r.open_time for r in rows], [r.close for r in rows], [r.volume for r in rows])
