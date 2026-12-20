"""Typy zdarzeń, „Pamięć rynku” (event study) i ranking wiarygodności źródeł.

Pamięć rynku: dla każdej wiadomości danego typu liczymy stopę zwrotu powiązanej monety
po 1 h i po 24 h od publikacji oraz stopę ponadprzeciętną (abnormal return) — różnicę
między zwrotem monety a zwrotem Bitcoina w tym samym oknie (BTC jako przybliżenie rynku).
Średnie z wielu zdarzeń pokazują typową reakcję rynku na dany rodzaj informacji.
"""

from collections import defaultdict

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Coin, News
from app.services.series import HOUR_MS, Series, load_series

# Kolejność ma znaczenie: pierwszy pasujący typ wygrywa.
EVENT_RULES: list[tuple[str, tuple[str, ...]]] = [
    ("hack", ("hack", "exploit", "drained", "stolen", "breach", "attacker")),
    ("etf", ("etf",)),
    ("regulation", ("sec ", "sec's", "regulator", "regulation", "lawsuit", "sues", "court", "ban ", "bans",
                    "cftc", "mica", "senate", "congress", "bill ", "legal")),
    ("listing", ("listing", "lists ", "delist", "listed")),
    ("partnership", ("partnership", "partners with", "integrat", "collaborat")),
    ("upgrade", ("upgrade", "hard fork", "mainnet", "testnet", "launches", "launch ")),
    ("macro", ("fed ", "federal reserve", "inflation", "interest rate", "cpi", "jobs report", "tariff")),
    ("liquidation", ("liquidat", "whale", "short squeeze")),
    ("adoption", ("treasury", "reserve", "adopt", "buys ", "acquires", "purchase")),
]

EVENT_LABELS = {
    "hack": "Atak / kradzież", "etf": "Fundusze ETF", "regulation": "Regulacje i sądy",
    "listing": "Notowanie na giełdzie", "partnership": "Partnerstwo", "upgrade": "Aktualizacja sieci",
    "macro": "Makroekonomia", "liquidation": "Likwidacje / wieloryby", "adoption": "Adopcja / zakupy",
}


def classify(title: str) -> str | None:
    text = f" {title.lower()} "
    for event, words in EVENT_RULES:
        if any(w in text for w in words):
            return event
    return None


def _reaction_rows(db: Session, coin: Coin | None = None) -> list[dict]:
    """Reakcje cen na wiadomości: jeden wiersz na parę (wiadomość, moneta)."""
    q = select(News).where(News.hidden.is_(False))
    news = [n for n in db.scalars(q) if n.coins]
    coins = {c.id: c for c in db.scalars(select(Coin))}
    btc = next((c for c in coins.values() if c.symbol == "BTC"), None)
    cache: dict[int, Series] = {}

    def series(cid: int) -> Series:
        if cid not in cache:
            cache[cid] = load_series(db, cid)
        return cache[cid]

    rows = []
    for n in news:
        t = int(n.published_at.timestamp() * 1000)
        for c in n.coins:
            if coin is not None and c.id != coin.id:
                continue
            s = series(c.id)
            r1, r24 = s.return_between(t, t + HOUR_MS), s.return_between(t, t + 24 * HOUR_MS)
            ar24 = None
            if r24 is not None:
                if btc is None or c.id == btc.id:
                    ar24 = r24
                else:
                    m24 = series(btc.id).return_between(t, t + 24 * HOUR_MS)
                    ar24 = None if m24 is None else r24 - m24
            rows.append({"news": n, "coin": c, "r1": r1, "r24": r24, "ar24": ar24})
    return rows


def _avg(values: list[float]) -> float | None:
    return round(sum(values) / len(values) * 100, 2) if values else None


def market_memory(db: Session, coin: Coin | None = None) -> list[dict]:
    groups: dict[str, list[dict]] = defaultdict(list)
    for row in _reaction_rows(db, coin):
        if row["news"].event_type:
            groups[row["news"].event_type].append(row)
    out = []
    for event, rows in groups.items():
        r1 = [r["r1"] for r in rows if r["r1"] is not None]
        r24 = [r["r24"] for r in rows if r["r24"] is not None]
        ar24 = [r["ar24"] for r in rows if r["ar24"] is not None]
        out.append({
            "event_type": event,
            "label": EVENT_LABELS.get(event, event),
            "events": len({r["news"].cluster_id or r["news"].id for r in rows}),
            "samples_24h": len(r24),
            "avg_1h_pct": _avg(r1),
            "avg_24h_pct": _avg(r24),
            "avg_abnormal_24h_pct": _avg(ar24),
            "share_up_24h_pct": round(sum(1 for x in r24 if x > 0) / len(r24) * 100, 1) if r24 else None,
        })
    out.sort(key=lambda x: x["samples_24h"], reverse=True)
    return out


def memory_for(db: Session, event_type: str | None) -> dict | None:
    if not event_type:
        return None
    return next((m for m in market_memory(db) if m["event_type"] == event_type), None)


def source_ranking(db: Session, min_samples: int = 5) -> list[dict]:
    """Trafność źródła: odsetek wiadomości z wyraźnym sentymentem, po których cena w ciągu 24 h
    poruszyła się w kierunku zgodnym z sentymentem. Dodatkowo średnia siła ruchu po wiadomości."""
    stats: dict[str, dict] = defaultdict(lambda: {"news": set(), "hits": 0, "samples": 0, "moves": []})
    for row in _reaction_rows(db):
        n = row["news"]
        st = stats[n.source]
        st["news"].add(n.id)
        if row["r24"] is None:
            continue
        st["moves"].append(abs(row["r24"]))
        if abs(n.sentiment) >= 0.15:
            st["samples"] += 1
            if (n.sentiment > 0) == (row["r24"] > 0):
                st["hits"] += 1
    total_news = defaultdict(int)
    for n in db.scalars(select(News).where(News.hidden.is_(False))):
        total_news[n.source] += 1
    out = []
    for source in sorted(set(total_news) | set(stats)):
        st = stats[source]
        enough = st["samples"] >= min_samples
        out.append({
            "source": source,
            "news_total": total_news[source],
            "samples": st["samples"],
            "hit_rate_pct": round(st["hits"] / st["samples"] * 100, 1) if enough else None,
            "avg_move_24h_pct": round(sum(st["moves"]) / len(st["moves"]) * 100, 2) if st["moves"] else None,
            "enough_data": enough,
        })
    out.sort(key=lambda x: (x["hit_rate_pct"] is None, -(x["hit_rate_pct"] or 0), -x["news_total"]))
    return out

