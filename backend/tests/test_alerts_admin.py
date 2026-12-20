from app.services.alerts import check_alerts
from tests.conftest import token_for
from tests.helpers import HOUR, NOW_H, add_candles, add_news


def test_price_alert_triggers_once_with_context(client, db, make_user):
    make_user("u@x.pl", "user")
    h = token_for(client, "u@x.pl")
    add_candles(db, "BTC", [100.0 + i for i in range(100)])  # cena końcowa 199
    add_news(db, "Bitcoin ETF inflows surge", NOW_H - HOUR)

    assert client.post("/api/alerts", json={"symbol": "BTC", "kind": "price_above", "value": 150}, headers=h).status_code == 201
    assert client.post("/api/alerts", json={"symbol": "BTC", "kind": "price_below", "value": 50}, headers=h).status_code == 201

    assert check_alerts(db) == 1
    assert check_alerts(db) == 0  # alert cenowy jest jednorazowy

    notes = client.get("/api/notifications", headers=h).json()
    assert len(notes) == 1 and notes[0]["title"].startswith("BTC powyżej")
    assert notes[0]["context"]["news"][0]["title"] == "Bitcoin ETF inflows surge"
    alerts = {a["kind"]: a for a in client.get("/api/alerts", headers=h).json()}
    assert alerts["price_above"]["active"] is False and alerts["price_below"]["active"] is True


def test_negative_news_alert_only_for_new_news(client, db, make_user):
    make_user("u@x.pl", "user")
    h = token_for(client, "u@x.pl")
    add_news(db, "Solana network outage crash", NOW_H - 2 * HOUR)  # starsza niż alert
    client.post("/api/alerts", json={"symbol": "SOL", "kind": "negative_news"}, headers=h)
    assert check_alerts(db) == 0
    add_news(db, "Solana validator hacked", NOW_H)
    assert check_alerts(db) == 1
    assert check_alerts(db) == 0


def test_alert_validation_and_ownership(client, make_user):
    make_user("a@x.pl", "user")
    make_user("b@x.pl", "user")
    ha, hb = token_for(client, "a@x.pl"), token_for(client, "b@x.pl")
    assert client.post("/api/alerts", json={"symbol": "BTC", "kind": "rsi_above", "value": 150}, headers=ha).status_code == 400
    assert client.post("/api/alerts", json={"symbol": "BTC", "kind": "nope", "value": 1}, headers=ha).status_code == 400
    alert = client.post("/api/alerts", json={"symbol": "BTC", "kind": "rsi_below", "value": 30}, headers=ha).json()
    assert client.delete(f"/api/alerts/{alert['id']}", headers=hb).status_code == 404
    assert client.delete(f"/api/alerts/{alert['id']}", headers=ha).status_code == 204
    assert client.get("/api/alerts").status_code == 401


def test_report_and_moderation_flow(client, db, make_user):
    make_user("u@x.pl", "user")
    make_user("m@x.pl", "moderator")
    add_news(db, "Fake Bitcoin giveaway", NOW_H)
    news_id = client.get("/api/news").json()[0]["id"]
    hu, hm = token_for(client, "u@x.pl"), token_for(client, "m@x.pl")

    assert client.post(f"/api/news/{news_id}/report", json={"reason": "fake"}, headers=hu).status_code == 201
    assert client.post(f"/api/news/{news_id}/report", json={"reason": "fake"}, headers=hu).status_code == 409
    assert client.get("/api/admin/reports", headers=hu).status_code == 403

    reports = client.get("/api/admin/reports", headers=hm).json()
    assert reports[0]["news"]["title"] == "Fake Bitcoin giveaway"
    assert client.post(f"/api/admin/reports/{reports[0]['id']}/resolve", json={"action": "hide"}, headers=hm).status_code == 200
    assert client.get("/api/news").json() == []
    assert client.get("/api/admin/reports", headers=hm).json() == []


def test_admin_settings_and_sources(client, make_user):
    make_user("a@x.pl", "admin")
    make_user("m@x.pl", "moderator")
    ha, hm = token_for(client, "a@x.pl"), token_for(client, "m@x.pl")
    assert client.get("/api/admin/settings", headers=hm).status_code == 403
    settings = {s["key"]: s for s in client.get("/api/admin/settings", headers=ha).json()}
    assert settings["pump_change_pct"]["value"] == 5.0
    assert client.put("/api/admin/settings/pump_change_pct", json={"value": 7}, headers=ha).status_code == 200
    assert {s["key"]: s for s in client.get("/api/admin/settings", headers=ha).json()}["pump_change_pct"]["value"] == 7.0

    sources = client.get("/api/admin/sources", headers=ha).json()
    assert len(sources) == 4
    sid = sources[0]["id"]
    assert client.patch(f"/api/admin/sources/{sid}", json={"enabled": False}, headers=ha).json()["enabled"] is False
    added = client.post("/api/admin/sources", json={"name": "The Block", "url": "https://www.theblock.co/rss.xml"}, headers=ha)
    assert added.status_code == 201
    actions = [a["action"] for a in client.get("/api/users/audit", headers=ha).json()]
    assert {"setting.change", "source.disable", "source.add"} <= set(actions)
