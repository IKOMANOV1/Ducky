import json

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Alert, Coin, News, Notification, User
from app.security import require
from app.services.alerts import KINDS

router = APIRouter(prefix="/api", tags=["alerts"])
MAX_ALERTS = 50


def alert_out(a: Alert) -> dict:
    return {"id": a.id, "symbol": a.coin.symbol, "kind": a.kind, "kind_label": KINDS[a.kind], "value": a.value,
            "active": a.active, "last_triggered_at": a.last_triggered_at, "created_at": a.created_at}


class AlertIn(BaseModel):
    symbol: str
    kind: str
    value: float = 0.0


class AlertPatch(BaseModel):
    active: bool


@router.get("/alerts/kinds")
def kinds():
    return [{"key": k, "label": v} for k, v in KINDS.items()]


@router.get("/alerts")
def list_alerts(db: Session = Depends(get_db), user: User = Depends(require("alerts.manage"))):
    return [alert_out(a) for a in db.scalars(select(Alert).where(Alert.user_id == user.id).order_by(Alert.id.desc()))]


@router.post("/alerts", status_code=201)
def create_alert(data: AlertIn, db: Session = Depends(get_db), user: User = Depends(require("alerts.manage"))):
    if data.kind not in KINDS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Nieznany typ alertu")
    if data.kind != "negative_news" and data.value <= 0:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Podaj wartość progu większą od zera")
    if data.kind in ("rsi_above", "rsi_below") and data.value >= 100:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "RSI przyjmuje wartości od 0 do 100")
    coin = db.scalar(select(Coin).where(Coin.symbol == data.symbol.upper()))
    if coin is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nieznana kryptowaluta")
    count = len(db.scalars(select(Alert.id).where(Alert.user_id == user.id)).all())
    if count >= MAX_ALERTS:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Możesz mieć najwyżej {MAX_ALERTS} alertów")
    alert = Alert(user_id=user.id, coin=coin, kind=data.kind, value=data.value)
    if data.kind == "negative_news":  # powiadamiamy tylko o wiadomościach opublikowanych od teraz
        alert.last_news_id = db.scalar(select(News.id).order_by(News.id.desc()).limit(1)) or 0
    db.add(alert)
    db.commit()
    return alert_out(alert)


def _own_alert(db: Session, user: User, alert_id: int) -> Alert:
    a = db.get(Alert, alert_id)
    if a is None or a.user_id != user.id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Nie znaleziono alertu")
    return a


@router.patch("/alerts/{alert_id}")
def patch_alert(alert_id: int, data: AlertPatch, db: Session = Depends(get_db),
                user: User = Depends(require("alerts.manage"))):
    a = _own_alert(db, user, alert_id)
    a.active = data.active
    db.commit()
    return alert_out(a)


@router.delete("/alerts/{alert_id}", status_code=204)
def delete_alert(alert_id: int, db: Session = Depends(get_db), user: User = Depends(require("alerts.manage"))):
    db.delete(_own_alert(db, user, alert_id))
    db.commit()


@router.get("/notifications")
def notifications(db: Session = Depends(get_db), user: User = Depends(require("alerts.manage"))):
    q = select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(50)
    return [{"id": n.id, "symbol": n.coin_symbol, "title": n.title, "body": n.body, "read": n.read,
             "created_at": n.created_at, "context": json.loads(n.context or "{}")} for n in db.scalars(q)]


@router.post("/notifications/read-all", status_code=204)
def read_all(db: Session = Depends(get_db), user: User = Depends(require("alerts.manage"))):
    db.execute(update(Notification).where(Notification.user_id == user.id).values(read=True))
    db.commit()
