"""Pobieranie wiadomości z kanałów RSS, powiązanie z kryptowalutami i ocena sentymentu."""

import html
import logging
import re
from datetime import datetime, timezone

import feedparser
import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.catalog import BY_SYMBOL
from app.models import Coin, News, Source
from app.services.events import classify
from app.services.sentiment import score

log = logging.getLogger(__name__)

# Publiczne kanały RSS serwisów branżowych (bez klucza API).
FEEDS: dict[str, str] = {
    "CoinDesk": "https://www.coindesk.com/arc/outboundfeeds/rss/",
    "Cointelegraph": "https://cointelegraph.com/rss",
    "Decrypt": "https://decrypt.co/feed",
    "Bitcoin Magazine": "https://bitcoinmagazine.com/.rss/full/",
}

_TAG = re.compile(r"<[^>]+>")
_SPACES = re.compile(r"\s+")


def clean_text(raw: str, limit: int = 400) -> str:
    text = _SPACES.sub(" ", html.unescape(_TAG.sub(" ", raw or ""))).strip()
    return text if len(text) <= limit else text[: limit - 1].rsplit(" ", 1)[0] + "…"


def _published(entry) -> datetime:
    t = entry.get("published_parsed") or entry.get("updated_parsed")
    return datetime(*t[:6], tzinfo=timezone.utc) if t else datetime.now(timezone.utc)


def parse_feed(content: bytes | str, source: str) -> list[dict]:
    parsed = feedparser.parse(content)
    items = []
    for e in parsed.entries:
        url, title = e.get("link"), clean_text(e.get("title", ""), 500)
        if not url or not title:
            continue
        items.append({
            "source": source,
            "title": title,
            "url": url,
            "summary": clean_text(e.get("summary", "")),
            "published_at": _published(e),
        })
    return items


def match_coins(text: str, symbols: list[str]) -> list[str]:
    """Symbole kryptowalut, o których mówi tekst."""
    lower = text.lower()
    found = []
    for sym in symbols:
        info = BY_SYMBOL.get(sym)
        if info is None:
            continue
        by_name = any(re.search(rf"\b{re.escape(n)}\b", lower) for n in info.names)
        by_ticker = any(re.search(rf"(?<![A-Za-z])\$?{re.escape(t)}(?![A-Za-z])", text) for t in info.tickers)
        if by_name or by_ticker:
            found.append(sym)
    return found


def save_news(db: Session, items: list[dict]) -> int:
    """Zapisuje nowe wiadomości (unikalność po adresie URL). Zwraca liczbę dodanych."""
    if not items:
        return 0
    coins = {c.symbol: c for c in db.scalars(select(Coin))}
    known = set(db.scalars(select(News.url).where(News.url.in_([i["url"] for i in items]))))
    added = 0
    for item in items:
        if item["url"] in known:
            continue
        known.add(item["url"])
        text = f"{item['title']}. {item['summary']}"
        news = News(**item, sentiment=score(item["title"]), event_type=classify(item["title"]))
        news.coins = [coins[s] for s in match_coins(text, list(coins))]
        db.add(news)
        added += 1
    db.commit()
    return added


def seed_sources(db: Session) -> None:
    known = set(db.scalars(select(Source.name)))
    db.add_all(Source(name=n, url=u) for n, u in FEEDS.items() if n not in known)
    db.commit()


def sync_news(db: Session) -> int:
    added = 0
    feeds = [(s.name, s.url) for s in db.scalars(select(Source).where(Source.enabled.is_(True)))]
    for source, url in feeds:
        try:
            resp = httpx.get(url, timeout=15, follow_redirects=True,
                             headers={"User-Agent": "Ducky/0.2 (praca dyplomowa)"})
            resp.raise_for_status()
            added += save_news(db, parse_feed(resp.content, source))
        except Exception as exc:  # jeden niedziałający kanał nie zatrzymuje pozostałych
            log.warning("Nie udało się pobrać %s: %s", source, exc)
            db.rollback()
    return added


def classify_missing(db: Session) -> int:
    """Nadaje typ zdarzenia wiadomościom zapisanym przed wprowadzeniem klasyfikacji."""
    changed = 0
    for n in db.scalars(select(News).where(News.event_type.is_(None))):
        event = classify(n.title)
        if event:
            n.event_type = event
            changed += 1
    db.commit()
    return changed
