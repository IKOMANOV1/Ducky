from app.services.backtest import max_drawdown, run_backtest
from app.services.clustering import cluster_items, cosine, tfidf, tokens
from app.services.events import classify
from app.services.moves import detect_moves
from app.services.pump import detect_pump
from tests.helpers import HOUR, add_candles, add_news, flat_then, ms_to_dt


# --- Wykrywanie ruchów ---------------------------------------------------------

def test_detect_moves_finds_and_merges_jumps():
    closes = flat_then(100, 100, {50: 4.0, 51: 3.0, 80: -5.0})
    times = [i * HOUR for i in range(100)]
    moves = detect_moves(times, closes, threshold_pct=2.5)
    assert [m["direction"] for m in moves] == ["up", "down"]
    assert moves[0]["t"] == 50 * HOUR and moves[0]["end_t"] == 51 * HOUR
    assert round(moves[0]["change_pct"], 1) == round((1.04 * 1.03 - 1) * 100, 1)
    assert moves[1]["change_pct"] == -5.0


def test_small_moves_are_ignored():
    closes = flat_then(100, 100, {})
    assert detect_moves([i * HOUR for i in range(100)], closes, threshold_pct=2.5) == []


def test_moves_endpoint_links_news(client, db):
    times = add_candles(db, "SOL", flat_then(150, 100, {140: -6.0}))
    move_t = times[140]
    add_news(db, "Solana exchange hacked, funds stolen", move_t - 1 * HOUR)
    add_news(db, "Bitcoin conference schedule announced", move_t - 2 * HOUR)  # inna moneta
    add_news(db, "Solana partnership announced", move_t - 30 * HOUR)  # poza oknem

    moves = client.get("/api/coins/SOL/moves").json()
    assert len(moves) == 1 and moves[0]["direction"] == "down"
    titles = [n["title"] for n in moves[0]["news"]]
    assert titles == ["Solana exchange hacked, funds stolen"]
    assert moves[0]["news"][0]["coin_specific"] is True


# --- Grupowanie i klasyfikacja wiadomości -------------------------------------

def test_tfidf_cosine_similar_titles():
    docs = [tokens("SEC approves spot Ethereum ETF applications"),
            tokens("Spot Ethereum ETFs approved by SEC"),
            tokens("Dogecoin rallies after Musk post")]
    v = tfidf(docs)
    assert cosine(v[0], v[1]) > 0.35 > cosine(v[0], v[2])


def test_cluster_items_groups_same_event():
    t0 = ms_to_dt(0)
    from datetime import timedelta
    items = [
        (1, t0, "SEC approves spot Ethereum ETF applications"),
        (2, t0 + timedelta(hours=1), "Dogecoin rallies after Musk post"),
        (3, t0 + timedelta(hours=2), "Spot Ethereum ETFs approved by SEC"),
        (4, t0 + timedelta(hours=80), "Spot Ethereum ETF approved by SEC again"),  # poza oknem 48 h
    ]
    assert cluster_items(items, threshold=0.35) == {1: 1, 2: 2, 3: 1, 4: 4}


def test_classify_events():
    assert classify("Exchange hacked, $40M drained") == "hack"
    assert classify("BlackRock bitcoin ETF sees record inflows") == "etf"
    assert classify("SEC sues crypto exchange") == "regulation"
    assert classify("Solana price holds steady") is None


# --- Pamięć rynku i ranking źródeł --------------------------------------------

def test_market_memory_and_source_ranking(client, db):
    n = 200
    btc = add_candles(db, "BTC", [100.0] * n)
    # Po każdej wiadomości o ataku ETH spada o 5% w kolejnej godzinie.
    eth = [100.0] * n
    for k in (40, 80, 120, 160):
        for i in range(k + 1, n):
            eth[i] *= 0.95
    add_candles(db, "ETH", eth)
    for k in (40, 80, 120, 160):
        add_news(db, f"Ethereum protocol exploit number {k}", btc[k] + 10 * 60_000, source="Wiarygodny")
        add_news(db, f"Ethereum rally incoming says influencer {k}", btc[k] + 20 * 60_000, source="Szum")

    memory = client.get("/api/coins/ETH/memory").json()
    hack = next(m for m in memory if m["event_type"] == "hack")
    assert hack["samples_24h"] == 4
    assert hack["avg_24h_pct"] == -5.0
    assert hack["avg_abnormal_24h_pct"] == -5.0  # BTC stał w miejscu
    assert hack["share_up_24h_pct"] == 0.0

    ranking = {r["source"]: r for r in client.get("/api/analytics/sources").json()}
    assert ranking["Wiarygodny"]["samples"] == 4
    assert ranking["Wiarygodny"]["enough_data"] is False  # minimum to 5 wiadomości

    from app.services.events import source_ranking
    ranked = {r["source"]: r for r in source_ranking(db, min_samples=3)}
    assert ranked["Wiarygodny"]["hit_rate_pct"] == 100.0  # negatywne wiadomości, cena spadła
    assert ranked["Szum"]["hit_rate_pct"] == 0.0  # pozytywne wiadomości, cena spadła


def test_news_list_groups_and_shows_memory(client, db):
    t = add_candles(db, "BTC", [100.0] * 60)
    add_news(db, "SEC approves spot Ethereum ETF applications", t[10], source="A")
    add_news(db, "Spot Ethereum ETFs approved by SEC", t[11], source="B")
    from app.services.clustering import cluster_recent
    cluster_recent(db, 0.35, hours=10_000)
    items = client.get("/api/news").json()
    assert len(items) == 1
    assert items[0]["source"] == "B" and items[0]["related"][0]["source"] == "A"
    assert items[0]["event_type"] == "etf"


# --- Wykrywacz pompowania ------------------------------------------------------

def test_pump_detection_levels():
    closes = [1.0] * 40 + [1.08]
    volumes = [100.0] * 40 + [600.0]
    alert = detect_pump(closes, volumes, news_6h=0, change_pct=5, volume_x=3)
    assert alert["level"] == "alert" and alert["volume_ratio"] == 6.0
    warning = detect_pump(closes, volumes, news_6h=2, change_pct=5, volume_x=3)
    assert warning["level"] == "warning"
    assert detect_pump(closes, [100.0] * 41, news_6h=0, change_pct=5, volume_x=3) is None  # brak wolumenu
    assert detect_pump([1.0] * 41, volumes, news_6h=0, change_pct=5, volume_x=3) is None  # brak wzrostu


# --- Symulator -----------------------------------------------------------------

def test_backtest_buy_hold_and_rsi():
    times = list(range(100))
    up = [100 + i for i in range(100)]
    bh = run_backtest(times, up, "buy_hold", {}, fee_pct=0)
    assert bh["return_pct"] == round((199 / 100 - 1) * 100, 2) == bh["buy_hold_return_pct"]
    assert bh["max_drawdown_pct"] == 0.0

    # Spadek (RSI < 30 → kupno), potem wzrost (RSI > 70 → sprzedaż z zyskiem).
    wave = [100 - i for i in range(30)] + [71 + 2 * i for i in range(40)]
    res = run_backtest(list(range(len(wave))), wave, "rsi", {"rsi_low": 30, "rsi_high": 70}, fee_pct=0.1)
    assert res["trades_count"] == 1
    assert res["trades"][0]["return_pct"] > 0
    assert res["win_rate_pct"] == 100.0


def test_max_drawdown():
    assert round(max_drawdown([100, 120, 90, 130]), 4) == -0.25


def test_backtest_endpoint(client, db):
    add_candles(db, "BTC", [100 + (i % 20) for i in range(300)])
    resp = client.post("/api/backtest", json={"symbol": "BTC", "strategy": "sma_cross", "limit": 300,
                                              "params": {"sma_fast": 5, "sma_slow": 15}})
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["trades_count"] > 0 and len(body["equity"]) > 10
    assert client.post("/api/backtest", json={"symbol": "BTC", "strategy": "magic"}).status_code == 400


# --- Porównanie ----------------------------------------------------------------

def test_compare_endpoint(client, db):
    add_candles(db, "BTC", [100 + i for i in range(200)])
    add_candles(db, "ETH", [200 + 2 * i for i in range(200)])
    add_candles(db, "DOGE", [100 - i * 0.2 for i in range(200)])
    body = client.get("/api/compare?symbols=BTC,ETH,DOGE&limit=168").json()
    m = {x["symbol"]: x for x in body["metrics"]}
    assert m["BTC"]["return_pct"] > 0 and m["DOGE"]["return_pct"] < 0
    corr = {(c["a"], c["b"]): c["value"] for c in body["correlation"]}
    assert corr[("BTC", "BTC")] == 1.0
    assert body["series"][0]["points"][0]["pct"] == 0.0
    assert client.get("/api/compare?symbols=BTC").status_code == 400


def test_compare_skips_coin_without_fresh_data():
    from app.services.compare import compare_series
    h = 3_600_000
    fresh = ([10**12 + i * h for i in range(50)], [100.0 + i for i in range(50)])
    stale = ([5 * 10**11 + i * h for i in range(50)], [5.0] * 50)
    body = compare_series({"BTC": fresh, "ETH": fresh, "TON": stale, "SUI": ([], [])}, "1h")
    assert body["missing"] == ["SUI", "TON"]
    assert [m["symbol"] for m in body["metrics"]] == ["BTC", "ETH"] and body["points"] == 50
    only_one = compare_series({"BTC": fresh, "TON": stale}, "1h")
    assert only_one["series"] == [] and only_one["missing"] == ["TON"]


def test_compare_shorter_history_does_not_cut_others():
    from app.services.compare import compare_series
    h = 3_600_000
    long = ([10**12 + i * h for i in range(168)], [100.0 + i for i in range(168)])
    short = ([10**12 + i * h for i in range(120, 168)], [1.0 + i / 100 for i in range(48)])
    body = compare_series({"BTC": long, "NEW": short}, "1h")
    assert body["points"] == 48 and body["missing"] == []  # wspólny okres zaczyna się, gdy dane mają obie monety


def test_compare_endpoint_survives_exchange_error(client, db, monkeypatch):
    from app.services import prices

    def boom(*a, **k):
        raise RuntimeError("Binance niedostępny")

    monkeypatch.setattr(prices, "fetch_klines", boom)
    add_candles(db, "BTC", [100 + i for i in range(200)])
    add_candles(db, "ETH", [200 + i for i in range(200)])
    resp = client.get("/api/compare?symbols=BTC,ETH,TON&limit=168")
    assert resp.status_code == 200
    assert resp.json()["missing"] == ["TON"]
