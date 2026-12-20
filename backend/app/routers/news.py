from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Coin, News, NewsReport, User
from app.security import require
from app.services.events import EVENT_LABELS, market_memory
from app.services.news import sync_news
from app.services.sentiment import label

router = APIRouter(prefix="/api/news", tags=["news"])

REPORT_REASONS = {"fake": "Fałszywa informacja", "wrong_coin": "Błędnie przypisana kryptowaluta",
                  "spam": "Spam / reklama", "other": "Inny powód"}


def news_out(n: News, memory: dict[str, dict] | None = None, related: list[News] | None = None) -> dict:
    m = (memory or {}).get(n.event_type) if n.event_type else None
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
        "event_type": n.event_type,
        "event_label": EVENT_LABELS.get(n.event_type) if n.event_type else None,
        "memory": {"avg_24h_pct": m["avg_24h_pct"], "avg_abnormal_24h_pct": m["avg_abnormal_24h_pct"],
                   "samples_24h": m["samples_24h"]} if m and m["samples_24h"] else None,
        "related": [{"id": r.id, "source": r.source, "title": r.title, "url": r.url} for r in (related or [])],
        "hidden": n.hidden,
    }


@router.get("")
def list_news(symbol: str | None = None, limit: int = Query(30, ge=1, le=100),
              grouped: bool = True, db: Session = Depends(get_db)):
    """Najnowsze wiadomości. Wiadomości o tym samym wydarzeniu łączone są w jedną pozycję."""
    q = select(News).where(News.hidden.is_(False)).order_by(News.published_at.desc()).limit(limit * 4)
    if symbol:
        q = q.where(News.coins.any(Coin.symbol == symbol.upper()))
    items = list(db.scalars(q))
    memory = {m["event_type"]: m for m in market_memory(db)}
    if not grouped:
        return [news_out(n, memory) for n in items[:limit]]
    groups: dict[int, list[News]] = {}
    for n in items:  # od najnowszych: pierwsza wiadomość grupy staje się jej reprezentantem
        groups.setdefault(n.cluster_id or n.id, []).append(n)
    return [news_out(g[0], memory, g[1:]) for g in list(groups.values())[:limit]]


class ReportIn(BaseModel):
    reason: str
    comment: str = Field("", max_length=500)


@router.post("/{news_id}/report", status_code=201)
def report(news_id: int, data: ReportIn, db: Session = Depends(get_db), user: User = Depends(require("news.report"))):
    if data.reason not in REPORT_REASONS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieznany powód zgłoszenia")
    if not db.get(News, news_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono wiadomości")
    duplicate = db.scalar(select(NewsReport).where(NewsReport.news_id == news_id, NewsReport.user_id == user.id,
                                                   NewsReport.status == "open"))
    if duplicate:
        raise HTTPException(status.HTTP_409_CONFLICT, "Ta wiadomość została już przez Ciebie zgłoszona")
    db.add(NewsReport(news_id=news_id, user_id=user.id, reason=data.reason, comment=data.comment))
    db.commit()
    return {"status": "open"}


@router.post("/sync")
def sync(db: Session = Depends(get_db), _: User = Depends(require("sources.manage"))):
    return {"added": sync_news(db)}
