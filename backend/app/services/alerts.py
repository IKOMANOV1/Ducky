"""Inteligentne alerty: sprawdzanie warunków i tworzenie powiadomień z kontekstem.

Powiadomienie zawiera nie tylko informację „cena przekroczyła próg”, ale też najnowsze
wiadomości o monecie i historyczną reakcję rynku na wiadomości tego samego typu.
"""

import json
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Alert, News, Notification
from app.services.events import EVENT_LABELS, market_memory
from app.services.market import coin_overview
from app.services.sentiment import label
from app.services.series import load_series

KINDS = {
    "price_above": "Cena powyżej",
    "price_below": "Cena poniżej",
    "change_24h": "Zmiana 24 h co najmniej (±%)",
    "rsi_above": "RSI powyżej",
    "rsi_below": "RSI poniżej",
    "negative_news": "Negatywna wiadomość",
}
ONE_SHOT = {"price_above", "price_below"}
COOLDOWN = timedelta(hours=6)


def _fmt(v: float) -> str:
    return f"{v:,.2f}".replace(",", " ").replace(".", ",") if v >= 1 else f"{v:.8f}".rstrip("0")


def build_context(db: Session, coin_id: int, memory: list[dict] | None = None) -> dict:
    since = datetime.now(timezone.utc) - timedelta(hours=12)
    q = (select(News).where(News.published_at >= since, News.hidden.is_(False))
         .order_by(News.published_at.desc()).limit(50))
    related = [n for n in db.scalars(q) if any(c.id == coin_id for c in n.coins)][:3]
    memory = memory if memory is not None else market_memory(db)
    top_event = next((n.event_type for n in related if n.event_type), None)
    reaction = next((m for m in memory if m["event_type"] == top_event), None)
    return {
        "news": [{"title": n.title, "url": n.url, "source": n.source,
                  "sentiment_label": label(n.sentiment)} for n in related],
        "memory": reaction,
    }


def check_alerts(db: Session) -> int:
    alerts = list(db.scalars(select(Alert).where(Alert.active.is_(True))))
    if not alerts:
        return 0
    now = datetime.now(timezone.utc)
    overviews: dict[int, dict] = {}
    memory = market_memory(db)
    created = 0

    for a in alerts:
        if a.kind != "negative_news" and a.kind not in ONE_SHOT and a.last_triggered_at:
            last = a.last_triggered_at if a.last_triggered_at.tzinfo else a.last_triggered_at.replace(tzinfo=timezone.utc)
            if now - last < COOLDOWN:
                continue
        title = body = None
        sym = a.coin.symbol

        if a.kind == "negative_news":
            q = (select(News).where(News.hidden.is_(False), News.sentiment <= -0.15,
                                    News.coins.any(id=a.coin_id), News.id > (a.last_news_id or 0))
                 .order_by(News.id.desc()))
            news = db.scalars(q).first()
            if news is not None:
                a.last_news_id = news.id
                title = f"{sym}: negatywna wiadomość"
                body = news.title
                if news.event_type:
                    body += f" (typ: {EVENT_LABELS.get(news.event_type, news.event_type)})"
        else:
            if a.coin_id not in overviews:
                s = load_series(db, a.coin_id, limit=200)
                overviews[a.coin_id] = coin_overview(s.closes, s.volumes) if len(s.closes) > 25 else {}
            ov = overviews[a.coin_id]
            price, ch, r = ov.get("price"), ov.get("change_24h"), ov.get("rsi")
            if a.kind == "price_above" and price is not None and price >= a.value:
                title, body = f"{sym} powyżej {_fmt(a.value)} USD", f"Aktualna cena: {_fmt(price)} USD."
            elif a.kind == "price_below" and price is not None and price <= a.value:
                title, body = f"{sym} poniżej {_fmt(a.value)} USD", f"Aktualna cena: {_fmt(price)} USD."
            elif a.kind == "change_24h" and ch is not None and abs(ch) >= a.value:
                title, body = f"{sym}: {'+' if ch > 0 else ''}{ch:.2f}% w 24 h", f"Próg alertu: ±{a.value:g}%."
            elif a.kind == "rsi_above" and r is not None and r >= a.value:
                title, body = f"{sym}: RSI {r:.0f} (powyżej {a.value:g})", "Strefa możliwego wykupienia."
            elif a.kind == "rsi_below" and r is not None and r <= a.value:
                title, body = f"{sym}: RSI {r:.0f} (poniżej {a.value:g})", "Strefa możliwego wyprzedania."

        if title is None:
            continue
        a.last_triggered_at = now
        if a.kind in ONE_SHOT:
            a.active = False
        db.add(Notification(user_id=a.user_id, alert_id=a.id, coin_symbol=sym, title=title, body=body,
                            context=json.dumps(build_context(db, a.coin_id, memory), default=str)))
        created += 1
    db.commit()
    return created
