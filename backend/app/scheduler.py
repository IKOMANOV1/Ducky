"""Cykliczne pobieranie danych w tle: ceny co minutę, wiadomości co 10 minut."""

import asyncio
import logging

from sqlalchemy import func, select

from app.db import SessionLocal
from app.models import Candle, Coin
from app.services.news import sync_news
from app.services.prices import sync_coin

log = logging.getLogger(__name__)

PRICE_EVERY_S = 60
NEWS_EVERY_S = 600


def _sync_prices() -> None:
    with SessionLocal() as db:
        for coin in db.scalars(select(Coin)):
            count = db.scalar(select(func.count()).where(Candle.coin_id == coin.id, Candle.interval == "1h"))
            try:
                # Pierwszy raz pobieramy historię, później tylko ostatnie świece.
                sync_coin(db, coin, "1h", 200 if count < 170 else 3)
            except Exception as exc:
                log.warning("Ceny %s: %s", coin.symbol, exc)
                db.rollback()


def _sync_news() -> None:
    with SessionLocal() as db:
        added = sync_news(db)
        log.info("Nowe wiadomości: %d", added)


async def run_forever() -> None:
    elapsed = NEWS_EVERY_S  # wiadomości pobieramy od razu przy starcie
    while True:
        try:
            await asyncio.to_thread(_sync_prices)
            if elapsed >= NEWS_EVERY_S:
                await asyncio.to_thread(_sync_news)
                elapsed = 0
        except Exception:
            log.exception("Błąd zadania w tle")
        await asyncio.sleep(PRICE_EVERY_S)
        elapsed += PRICE_EVERY_S
