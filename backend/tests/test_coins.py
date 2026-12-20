from app.services import prices
from tests.conftest import token_for


import time

NOW_H = int(time.time() // 3600 * 3600 * 1000)


def fake_klines(pair, interval="1h", limit=500):
    """Świece kończące się w bieżącej godzinie (dane „świeże”)."""
    n = 150
    return [
        {"open_time": NOW_H - (n - 1 - i) * 3_600_000, "open": 100 + i, "high": 101 + i,
         "low": 99 + i, "close": 100 + i, "volume": 10.0}
        for i in range(n)
    ]


def test_candles_are_fetched_once_and_include_rsi(client, monkeypatch):
    calls = []
    monkeypatch.setattr(prices, "fetch_klines", lambda *a, **k: calls.append(1) or fake_klines(*a, **k))

    resp = client.get("/api/coins/btc/candles")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 150
    assert data[0]["rsi"] is None
    assert data[-1]["rsi"] == 100.0

    client.get("/api/coins/BTC/candles")
    assert len(calls) == 1  # drugie wywołanie czyta już z bazy


def test_unknown_coin_and_interval(client):
    assert client.get("/api/coins/NOPE/candles").status_code == 404
    assert client.get("/api/coins/BTC/candles?interval=7m").status_code == 400


def test_watchlist(client, make_user):
    make_user("u@x.pl", "user")
    h = token_for(client, "u@x.pl")
    assert client.put("/api/watchlist/eth", headers=h).status_code == 204
    assert client.get("/api/watchlist", headers=h).json() == [{"symbol": "ETH", "name": "Ethereum"}]
    assert client.delete("/api/watchlist/eth", headers=h).status_code == 204
    assert client.get("/api/watchlist", headers=h).json() == []


def test_market_overview(client, monkeypatch):
    monkeypatch.setattr(prices, "fetch_klines", lambda pair, interval="1h", limit=500: [
        {"open_time": 1_700_000_000_000 + i * 3_600_000, "open": 100.0, "high": 100.0,
         "low": 100.0, "close": 100.0 + i, "volume": 2.0}
        for i in range(200)
    ])
    data = client.get("/api/market").json()
    coins = data["coins"]
    assert len(coins) == 15
    btc = next(c for c in coins if c["symbol"] == "BTC")
    assert btc["price"] == 299.0
    assert btc["change_1h"] == round((299 / 298 - 1) * 100, 2)
    assert btc["change_24h"] == round((299 / 275 - 1) * 100, 2)
    assert btc["change_7d"] == round((299 / 131 - 1) * 100, 2)
    assert btc["volume_24h"] == sum((276 + i) * 2.0 for i in range(24))
    assert btc["rsi"] == 100.0
    assert 40 <= len(btc["sparkline"]) <= 44 and btc["sparkline"][-1] == 299.0
    assert [c["rank"] for c in coins] == list(range(1, 16))
    assert data["stats"] == {"news_24h": 0, "sentiment_24h": None}
