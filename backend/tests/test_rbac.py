from tests.conftest import token_for


def test_register_and_me(client):
    resp = client.post("/api/auth/register", json={"email": "Jan@Example.com", "password": "haslo12345"})
    assert resp.status_code == 201
    assert resp.json()["role"] == "user"
    me = client.get("/api/auth/me", headers=token_for(client, "jan@example.com"))
    assert me.json()["email"] == "jan@example.com"


def test_guest_and_user_cannot_list_users(client, make_user):
    assert client.get("/api/users").status_code == 401
    make_user("u@x.pl", "user")
    assert client.get("/api/users", headers=token_for(client, "u@x.pl")).status_code == 403


def test_admin_promotes_user_to_moderator(client, make_user):
    make_user("a@x.pl", "admin")
    target = make_user("u@x.pl", "user")
    resp = client.patch(f"/api/users/{target.id}/role", json={"role": "moderator"},
                        headers=token_for(client, "a@x.pl"))
    assert resp.status_code == 200
    assert resp.json()["role"] == "moderator"
    audit = client.get("/api/users/audit", headers=token_for(client, "a@x.pl")).json()
    assert audit[0]["action"] == "role.change"


def test_admin_cannot_create_admin_or_touch_other_admin(client, make_user):
    make_user("a@x.pl", "admin")
    other = make_user("b@x.pl", "admin")
    user = make_user("u@x.pl", "user")
    h = token_for(client, "a@x.pl")
    assert client.patch(f"/api/users/{user.id}/role", json={"role": "admin"}, headers=h).status_code == 403
    assert client.patch(f"/api/users/{other.id}/role", json={"role": "user"}, headers=h).status_code == 403


def test_moderator_blocks_user_and_blocked_user_is_rejected(client, make_user):
    make_user("m@x.pl", "moderator")
    user = make_user("u@x.pl", "user")
    user_headers = token_for(client, "u@x.pl")
    resp = client.post(f"/api/users/{user.id}/block", json={"hours": 2}, headers=token_for(client, "m@x.pl"))
    assert resp.status_code == 200
    assert client.get("/api/auth/me", headers=user_headers).status_code == 403


def test_superadmin_can_create_admin(client, make_user):
    user = make_user("u@x.pl", "user")
    h = token_for(client, "admin@ducky.local", "zmien-mnie")
    resp = client.patch(f"/api/users/{user.id}/role", json={"role": "admin"}, headers=h)
    assert resp.status_code == 200
