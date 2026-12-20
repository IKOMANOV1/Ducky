import logging

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session


from app.db import get_db
from app.models import Coin
from app.services.backtest import STRATEGIES, run_backtest
from app.services.events import market_memory, source_ranking
from app.services.prices import ALLOWED_INTERVALS, ensure_candles
from app.services.series import load_series

log = logging.getLogger(__name__)

router = APIRouter(prefix="/api", tags=["analytics"])


@router.get("/analytics/memory")
def memory(db: Session = Depends(get_db)):
    """Pamięć rynku dla wszystkich monitorowanych kryptowalut."""
    return market_memory(db)


@router.get("/analytics/sources")
def sources(db: Session = Depends(get_db)):
    return source_ranking(db)


@router.get("/backtest/strategies")
def strategies():
    return [{"key": k, "description": v} for k, v in STRATEGIES.items()]


class BacktestIn(BaseModel):
    symbol: str
    strategy: str
    interval: str = "1h"
    limit: int = Field(720, ge=50, le=1000)
    fee_pct: float = Field(0.1, ge=0, le=2)
    initial: float = Field(1000, gt=0, le=1e9)
    params: dict[str, float] = {}


@router.post("/backtest")
def backtest(data: BacktestIn, db: Session = Depends(get_db)):
    if data.strategy not in STRATEGIES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieznana strategia")
    if data.interval not in ALLOWED_INTERVALS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieobsługiwany interwał")
    coin = db.query(Coin).filter_by(symbol=data.symbol.upper()).one_or_none()
    if coin is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nieznana kryptowaluta")
    try:
        ensure_candles(db, coin, data.interval, min_count=data.limit, history=1000)
    except Exception as exc:  # brak odpowiedzi giełdy nie może psuć odpowiedzi API
        log.warning("Nie udało się odświeżyć świec %s: %s", coin.symbol, exc)
        db.rollback()
    s = load_series(db, coin.id, data.interval, data.limit)
    try:
        result = run_backtest(s.times, s.closes, data.strategy, data.params, data.fee_pct, data.initial)
    except ValueError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc))
    return {"symbol": coin.symbol, "interval": data.interval, **result}
