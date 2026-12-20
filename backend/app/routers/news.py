from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Coin, News, User
from app.security import require
from app.services.news import sync_news
from app.services.sentiment import label

router = APIRouter(prefix="/api/news", tags=["news"])


def news_out(n: News) -> dict:
    return {
        "id": n.id,
        "source": n.source,
        "title": n.title,
        "url": n.url,
        "summary": n.summary,
        "published_at": n.published_at,
        "sentiment": n.sentiment,
        "sentiment_label": label(n.sentiment),
        "coins": [c.symbol for c in n.coins],
    }


@router.get("")
def list_news(symbol: str | None = None, limit: int = Query(30, ge=1, le=100), db: Session = Depends(get_db)):
    q = select(News).order_by(News.published_at.desc()).limit(limit)
    if symbol:
        q = q.where(News.coins.any(Coin.symbol == symbol.upper()))
    return [news_out(n) for n in db.scalars(q)]


@router.post("/sync")
def sync(db: Session = Depends(get_db), _: User = Depends(require("sources.manage"))):
    return {"added": sync_news(db)}
