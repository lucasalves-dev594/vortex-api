from tests.conftest import register_and_login


def test_register_duplicate_email_conflict(client):
    register_and_login(client)
    r = client.post(
        "/auth/register",
        json={"email": "LUCAS@example.com", "name": "X", "password": "outra-senha-123"},
    )
    assert r.status_code == 409


def test_register_rejects_short_password(client):
    r = client.post(
        "/auth/register", json={"email": "a@b.com", "name": "A", "password": "123"}
    )
    assert r.status_code == 422


def test_login_wrong_password(client):
    register_and_login(client)
    r = client.post("/auth/login", data={"username": "lucas@example.com", "password": "errada-123"})
    assert r.status_code == 401


def test_protected_route_requires_token(client):
    assert client.get("/workouts").status_code == 401
    assert client.get("/auth/me", headers={"Authorization": "Bearer lixo"}).status_code == 401


def test_me_and_update_profile(client, auth):
    assert client.get("/auth/me", headers=auth).json()["weight_kg"] == 80
    r = client.patch("/auth/me", json={"weight_kg": 78.5, "timezone": "America/Sao_Paulo"}, headers=auth)
    assert r.status_code == 200 and r.json()["weight_kg"] == 78.5
    assert client.patch("/auth/me", json={"timezone": "Marte/Olympus"}, headers=auth).status_code == 422


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
