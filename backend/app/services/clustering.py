"""Grupowanie wiadomości o tym samym wydarzeniu.

Nagłówki zamieniamy na wektory TF-IDF i porównujemy podobieństwem cosinusowym.
Wiadomości przeglądane są chronologicznie; nowa wiadomość dołącza do istniejącej grupy,
jeśli jej podobieństwo do którejkolwiek wiadomości z grupy (z ostatnich 48 h) przekracza próg.
Implementacja jest własna (bez scikit-learn), aby każdy krok można było opisać w pracy.
"""

import math
import re
from collections import Counter
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import News

STOPWORDS = set("""
a an the and or but if of to in on at by for with from as is are was were be been being it its this that these
those into over after before about than then so such not no new says said will would can could may might has have
had do does did up down out more most less just also amid what why how who when where which while week day today
""".split())

_WORD = re.compile(r"[a-z0-9$]+")


def tokens(text: str) -> list[str]:
    return [w for w in _WORD.findall(text.lower()) if len(w) > 2 and w not in STOPWORDS]


def tfidf(docs: list[list[str]]) -> list[dict[str, float]]:
    n = len(docs)
    df = Counter(w for d in docs for w in set(d))
    vectors = []
    for d in docs:
        tf = Counter(d)
        v = {w: (c / len(d)) * (math.log((1 + n) / (1 + df[w])) + 1) for w, c in tf.items()} if d else {}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vectors.append({w: x / norm for w, x in v.items()})
    return vectors


def cosine(a: dict[str, float], b: dict[str, float]) -> float:
    if len(a) > len(b):
        a, b = b, a
    return sum(x * b.get(w, 0.0) for w, x in a.items())


def cluster_items(items: list[tuple[int, datetime, str]], threshold: float, window_h: int = 48) -> dict[int, int]:
    """items: (id, opublikowano, tytuł) posortowane rosnąco po czasie. Zwraca id -> cluster_id."""
    vectors = tfidf([tokens(t) for _, _, t in items])
    assignment: dict[int, int] = {}
    for i, (nid, published, _) in enumerate(items):
        best, best_sim = None, threshold
        for j in range(i - 1, -1, -1):
            oid, opub, _ = items[j]
            if published - opub > timedelta(hours=window_h):
                break
            sim = cosine(vectors[i], vectors[j])
            if sim >= best_sim:
                best, best_sim = assignment[oid], sim
        assignment[nid] = best if best is not None else nid
    return assignment


def cluster_recent(db: Session, threshold: float, hours: int = 96) -> int:
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    news = list(db.scalars(select(News).where(News.published_at >= since).order_by(News.published_at, News.id)))
    assignment = cluster_items([(n.id, n.published_at, n.title) for n in news], threshold)
    changed = 0
    for n in news:
        if n.cluster_id != assignment[n.id]:
            n.cluster_id = assignment[n.id]
            changed += 1
    db.commit()
    return changed
