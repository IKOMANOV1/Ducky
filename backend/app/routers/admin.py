"""Panel moderatora i administratora."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field, HttpUrl
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import AuditLog, Coin, News, NewsReport, Source, User
from app.routers.news import REPORT_REASONS
from app.security import require
from app.settings_store import all_settings, set_setting

router = APIRouter(prefix="/api/admin", tags=["admin"])


def _log(db: Session, actor: User, action: str, target: str, details: str = "") -> None:
    db.add(AuditLog(actor_id=actor.id, action=action, target=target, details=details))


# --- Zgłoszenia wiadomości (moderator) ------------------------------------------

@router.get("/reports")
def reports(state: str = Query("open"), db: Session = Depends(get_db), _: User = Depends(require("news.moderate"))):
    q = select(NewsReport).where(NewsReport.status == state).order_by(NewsReport.id.desc()).limit(200)
    return [{
        "id": r.id, "reason": r.reason, "reason_label": REPORT_REASONS.get(r.reason, r.reason), "comment": r.comment,
        "status": r.status, "created_at": r.created_at, "reporter": r.user.email,
        "news": {"id": r.news.id, "title": r.news.title, "url": r.news.url, "source": r.news.source,
                 "coins": [c.symbol for c in r.news.coins], "hidden": r.news.hidden},
    } for r in db.scalars(q)]


class ResolveIn(BaseModel):
    action: str  # hide / dismiss / set_coins
    coins: list[str] = []


@router.post("/reports/{report_id}/resolve")
def resolve(report_id: int, data: ResolveIn, db: Session = Depends(get_db),
            actor: User = Depends(require("news.moderate"))):
    report = db.get(NewsReport, report_id)
    if report is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono zgłoszenia")
    news = report.news
    if data.action == "hide":
        news.hidden = True
        detail = "ukryto wiadomość"
    elif data.action == "set_coins":
        coins = list(db.scalars(select(Coin).where(Coin.symbol.in_([c.upper() for c in data.coins]))))
        news.coins = coins
        detail = "kryptowaluty: " + (", ".join(c.symbol for c in coins) or "brak")
    elif data.action == "dismiss":
        detail = "odrzucono zgłoszenie"
    else:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieznana akcja")
    # Wszystkie otwarte zgłoszenia tej wiadomości zamykamy jedną decyzją.
    for r in db.scalars(select(NewsReport).where(NewsReport.news_id == news.id, NewsReport.status == "open")):
        r.status = "dismissed" if data.action == "dismiss" else "resolved"
        r.resolved_by, r.resolved_at = actor.id, datetime.now(timezone.utc)
    _log(db, actor, f"report.{data.action}", f"news:{news.id}", detail)
    db.commit()
    return {"status": "ok"}


@router.patch("/news/{news_id}")
def set_hidden(news_id: int, hidden: bool, db: Session = Depends(get_db),
               actor: User = Depends(require("news.moderate"))):
    news = db.get(News, news_id)
    if news is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono wiadomości")
    news.hidden = hidden
    _log(db, actor, "news.hide" if hidden else "news.show", f"news:{news_id}")
    db.commit()
    return {"id": news_id, "hidden": hidden}


# --- Źródła i ustawienia (administrator) ---------------------------------------

class SourceIn(BaseModel):
    name: str = Field(min_length=2, max_length=64)
    url: HttpUrl


class SourcePatch(BaseModel):
    enabled: bool


def _source_out(s: Source) -> dict:
    return {"id": s.id, "name": s.name, "url": s.url, "enabled": s.enabled}


@router.get("/sources")
def list_sources(db: Session = Depends(get_db), _: User = Depends(require("sources.manage"))):
    return [_source_out(s) for s in db.scalars(select(Source).order_by(Source.id))]


@router.post("/sources", status_code=201)
def add_source(data: SourceIn, db: Session = Depends(get_db), actor: User = Depends(require("sources.manage"))):
    if db.scalar(select(Source).where(Source.name == data.name)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Źródło o tej nazwie już istnieje")
    s = Source(name=data.name, url=str(data.url))
    db.add(s)
    _log(db, actor, "source.add", f"source:{data.name}", str(data.url))
    db.commit()
    return _source_out(s)


@router.patch("/sources/{source_id}")
def patch_source(source_id: int, data: SourcePatch, db: Session = Depends(get_db),
                 actor: User = Depends(require("sources.manage"))):
    s = db.get(Source, source_id)
    if s is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono źródła")
    s.enabled = data.enabled
    _log(db, actor, "source.enable" if data.enabled else "source.disable", f"source:{s.name}")
    db.commit()
    return _source_out(s)


@router.get("/settings")
def get_settings(db: Session = Depends(get_db), _: User = Depends(require("sources.manage"))):
    return all_settings(db)


class SettingIn(BaseModel):
    value: float


@router.put("/settings/{key}")
def put_setting(key: str, data: SettingIn, db: Session = Depends(get_db),
                actor: User = Depends(require("sources.manage"))):
    try:
        set_setting(db, key, data.value)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nieznany parametr")
    _log(db, actor, "setting.change", f"setting:{key}", str(data.value))
    db.commit()
    return {"key": key, "value": data.value}
