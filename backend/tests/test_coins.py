from app.services import prices
from tests.conftest import token_for


def fake_klines(pair, interval="1h", limit=500):
    return [
        {"open_time": 1_700_000_000_000 + i * 3_600_000, "open": 100 + i, "high": 101 + i,
         "low": 99 + i, "close": 100 + i, "volume": 10.0}
        for i in range(40)
    ]


def test_candles_are_fetched_once_and_include_rsi(client, monkeypatch):
    calls = []
    monkeypatch.setattr(prices, "fetch_klines", lambda *a, **k: calls.append(1) or fake_klines(*a, **k))

    resp = client.get("/api/coins/btc/candles")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 40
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
