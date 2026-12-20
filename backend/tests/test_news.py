from app.services.news import clean_text, match_coins, parse_feed, save_news
from app.services.sentiment import label, score

SYMBOLS = ["BTC", "ETH", "SOL", "DOT", "LINK", "TON"]

RSS = b"""<?xml version="1.0"?>
<rss version="2.0"><channel><title>Test</title>
<item><title>Bitcoin surges to record high as ETF inflows soar</title>
<link>https://example.com/a</link><description>&lt;p&gt;BTC climbed &amp;amp; ETH followed.&lt;/p&gt;</description>
<pubDate>Sun, 20 Dec 2026 08:00:00 GMT</pubDate></item>
<item><title>Exchange hacked, Solana users lose funds</title>
<link>https://example.com/b</link><description>Funds drained.</description>
<pubDate>Sun, 20 Dec 2026 09:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_match_coins_by_name_and_ticker():
    assert match_coins("Bitcoin and $ETH rally", SYMBOLS) == ["BTC", "ETH"]
    assert match_coins("Polkadot parachain news", SYMBOLS) == ["DOT"]


def test_common_words_are_not_tickers():
    text = "Click the link, sol y sombra, a ton of data, dot com era"
    assert match_coins(text, SYMBOLS) == []


def test_sentiment_uses_crypto_lexicon():
    assert label(score("Bitcoin surges to record high as ETF inflows soar")) == "positive"
    assert label(score("Exchange hacked, prices crash")) == "negative"
    assert label(score("Solana price holds steady")) == "neutral"


def test_clean_text_strips_html():
    assert clean_text("<p>BTC &amp; ETH</p>") == "BTC & ETH"


def test_parse_and_save_feed(client, db):
    items = parse_feed(RSS, "Test")
    assert len(items) == 2
    assert items[0]["summary"] == "BTC climbed & ETH followed."
    assert save_news(db, items) == 2
    assert save_news(db, items) == 0  # duplikaty po URL są pomijane

    all_news = client.get("/api/news").json()
    assert [n["title"][:8] for n in all_news] == ["Exchange", "Bitcoin "]  # najnowsze pierwsze
    assert all_news[1]["coins"] == ["BTC", "ETH"]
    assert all_news[1]["sentiment_label"] == "positive"
    assert all_news[0]["sentiment_label"] == "negative"

    sol = client.get("/api/news?symbol=sol").json()
    assert [n["coins"] for n in sol] == [["SOL"]]
