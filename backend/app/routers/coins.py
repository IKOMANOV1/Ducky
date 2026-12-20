from datetime import datetime, timedelta, timezone

import httpx
import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Candle, Coin, News, User, WatchlistItem
from app.schemas import CandleOut, CoinOut
from app.security import require
from app.services.indicators import rsi
from app.services.market import market_overview
from app.services.prices import ALLOWED_INTERVALS, sync_coin

router = APIRouter(prefix="/api", tags=["coins"])


def _coin(db: Session, symbol: str) -> Coin:
    coin = db.scalar(select(Coin).where(Coin.symbol == symbol.upper()))
    if not coin:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nieznana kryptowaluta")
    return coin


@router.get("/coins", response_model=list[CoinOut])
def list_coins(db: Session = Depends(get_db)):
    return [CoinOut(symbol=c.symbol, name=c.name) for c in db.scalars(select(Coin).order_by(Coin.id))]


@router.get("/market")
def market(db: Session = Depends(get_db)):
    """Tabela rynku oraz zbiorcze statystyki wiadomości z ostatnich 24 godzin."""
    since = datetime.now(timezone.utc) - timedelta(hours=24)
    count, avg = db.execute(
        select(func.count(News.id), func.avg(News.sentiment)).where(News.published_at >= since)
    ).one()
    return {
        "coins": market_overview(db),
        "stats": {"news_24h": count, "sentiment_24h": None if avg is None else round(float(avg), 3)},
    }


@router.get("/coins/{symbol}/candles", response_model=list[CandleOut])
def candles(
    symbol: str,
    interval: str = Query("1h"),
    limit: int = Query(300, ge=20, le=1000),
    db: Session = Depends(get_db),
):
    """Świece z bazy wraz z RSI(14). Przy pustej bazie dane pobierane są z Binance."""
    if interval not in ALLOWED_INTERVALS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieobsługiwany interwał")
    coin = _coin(db, symbol)

    def load():
        q = (select(Candle).where(Candle.coin_id == coin.id, Candle.interval == interval)
             .order_by(Candle.open_time.desc()).limit(limit))
        return list(reversed(db.scalars(q).all()))

    rows = load()
    if not rows:
        try:
            sync_coin(db, coin, interval)
        except httpx.HTTPError:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Nie udało się pobrać danych z giełdy")
        rows = load()

    closes = pd.Series([r.close for r in rows], dtype=float)
    rsi_values = rsi(closes)
    return [
        CandleOut(t=r.open_time, o=r.open, h=r.high, l=r.low, c=r.close, v=r.volume,
                  rsi=None if pd.isna(x) else round(float(x), 2))
        for r, x in zip(rows, rsi_values)
    ]


@router.post("/coins/{symbol}/sync")
def sync(symbol: str, interval: str = "1h", db: Session = Depends(get_db),
         _: User = Depends(require("sources.manage"))):
    coin = _coin(db, symbol)
    return {"saved": sync_coin(db, coin, interval)}


@router.get("/watchlist", response_model=list[CoinOut])
def get_watchlist(db: Session = Depends(get_db), user: User = Depends(require("watchlist.manage"))):
    items = db.scalars(select(WatchlistItem).where(WatchlistItem.user_id == user.id))
    return [CoinOut(symbol=i.coin.symbol, name=i.coin.name) for i in items]


@router.put("/watchlist/{symbol}", status_code=204)
def add_to_watchlist(symbol: str, db: Session = Depends(get_db),
                     user: User = Depends(require("watchlist.manage"))):
    coin = _coin(db, symbol)
    if not db.get(WatchlistItem, (user.id, coin.id)):
        db.add(WatchlistItem(user_id=user.id, coin_id=coin.id))
        db.commit()


@router.delete("/watchlist/{symbol}", status_code=204)
def remove_from_watchlist(symbol: str, db: Session = Depends(get_db),
                          user: User = Depends(require("watchlist.manage"))):
    coin = _coin(db, symbol)
    item = db.get(WatchlistItem, (user.id, coin.id))
    if item:
        db.delete(item)
        db.commit()
