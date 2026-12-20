"""Moduł „Dlaczego to się rusza?”.

1. Wykrywanie istotnych ruchów ceny: zmiana świecy godzinowej przekracza jednocześnie
   próg procentowy i k odchyleń standardowych zmian godzinowych (ruch nietypowy dla danej monety).
   Kolejne świece w tym samym kierunku łączone są w jeden ruch.
2. Powiązanie ruchu z wiadomościami z okna czasowego wokół ruchu. Kandydaci są oceniani:
   bliskość w czasie, siła sentymentu, zgodność kierunku sentymentu z kierunkiem ruchu
   oraz to, czy wiadomość dotyczy tej monety, czy całego rynku.
"""

from datetime import datetime, timedelta, timezone
from statistics import pstdev

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Coin, News
from app.services.sentiment import label
from app.services.series import HOUR_MS


def detect_moves(times: list[int], closes: list[float], threshold_pct: float, k: float = 3.0,
                 max_moves: int = 20) -> list[dict]:
    if len(closes) < 3:
        return []
    returns = [closes[i] / closes[i - 1] - 1 for i in range(1, len(closes))]
    thr = max(threshold_pct / 100, k * pstdev(returns))
    moves: list[dict] = []
    for i, r in enumerate(returns, start=1):
        if abs(r) < thr:
            continue
        last = moves[-1] if moves else None
        if last and last["end_index"] == i - 1 and (r > 0) == (last["change"] > 0):
            last["change"] = (1 + last["change"]) * (1 + r) - 1
            last["end_index"] = i
            last["end_t"] = times[i]
        else:
            moves.append({"t": times[i], "end_t": times[i], "end_index": i, "change": r,
                          "price_before": closes[i - 1]})
    for m in moves:
        m["change_pct"] = round(m.pop("change") * 100, 2)
        m["price_after"] = closes[m.pop("end_index")]
        m["direction"] = "up" if m["change_pct"] > 0 else "down"
    return moves[-max_moves:]


def _score(news: News, coin: Coin, move: dict) -> float:
    center = move["t"] + HOUR_MS // 2
    published = int(news.published_at.timestamp() * 1000)
    hours = abs(published - center) / HOUR_MS
    coin_linked = any(c.id == coin.id for c in news.coins)
    relevance = 1.0 if coin_linked else 0.35
    sentiment_dir = label(news.sentiment)
    agrees = (sentiment_dir == "positive" and move["direction"] == "up") or \
             (sentiment_dir == "negative" and move["direction"] == "down")
    return round(relevance * (1 / (1 + hours)) * (1 + abs(news.sentiment)) * (1.5 if agrees else 1.0), 4)


def explain_moves(db: Session, coin: Coin, moves: list[dict], before_h: float, after_h: float) -> list[dict]:
    if not moves:
        return []
    start = datetime.fromtimestamp(min(m["t"] for m in moves) / 1000, timezone.utc) - timedelta(hours=before_h)
    end = datetime.fromtimestamp(max(m["end_t"] for m in moves) / 1000, timezone.utc) + timedelta(hours=1 + after_h)
    q = (select(News).where(News.published_at >= start, News.published_at <= end, News.hidden.is_(False))
         .order_by(News.published_at))
    candidates = [n for n in db.scalars(q) if not n.coins or any(c.id == coin.id for c in n.coins)]

    result = []
    for m in moves:
        lo = m["t"] - before_h * HOUR_MS
        hi = m["end_t"] + HOUR_MS + after_h * HOUR_MS
        scored = []
        for n in candidates:
            p = int(n.published_at.timestamp() * 1000)
            if lo <= p <= hi:
                scored.append((_score(n, coin, m), n))
        scored.sort(key=lambda x: x[0], reverse=True)
        result.append({
            **m,
            "news": [
                {"id": n.id, "title": n.title, "url": n.url, "source": n.source, "published_at": n.published_at,
                 "sentiment_label": label(n.sentiment), "score": s,
                 "coin_specific": any(c.id == coin.id for c in n.coins)}
                for s, n in scored[:3]
            ],
        })
    return result
