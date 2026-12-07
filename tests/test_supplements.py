from tests.conftest import register_and_login

CREATINE = {
    "name": "Creatina",
    "serving_size": 3,
    "unit": "g",
    "daily_servings": 1,
    "container_servings": 100,
    "price_brl": 100,
}


def make(client, auth, **over):
    r = client.post("/supplements", json={**CREATINE, **over}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def test_new_supplement_starts_with_full_container(client, auth):
    assert make(client, auth)["servings_remaining"] == 100


def test_stock_and_cost(client, auth):
    s = make(client, auth, servings_remaining=20)
    st = client.get(f"/supplements/{s['id']}/stock", headers=auth).json()
    assert st["days_remaining"] == 20
    assert st["low_stock"] is False
    assert st["cost_per_serving"] == 1.0
    assert st["cost_per_30_days"] == 30.0


def test_low_stock_flag(client, auth):
    s = make(client, auth, servings_remaining=5)
    assert client.get(f"/supplements/{s['id']}/stock", headers=auth).json()["low_stock"] is True


def test_intake_decrements_stock_and_never_goes_negative(client, auth):
    s = make(client, auth, servings_remaining=1.5)
    r = client.post(f"/supplements/{s['id']}/intake", json={"servings": 1}, headers=auth)
    assert r.status_code == 201
    assert client.get(f"/supplements/{s['id']}", headers=auth).json()["servings_remaining"] == 0.5
    client.post(f"/supplements/{s['id']}/intake", json={"servings": 1}, headers=auth)
    assert client.get(f"/supplements/{s['id']}", headers=auth).json()["servings_remaining"] == 0
    assert len(client.get(f"/supplements/{s['id']}/intake", headers=auth).json()) == 2


def test_supplement_isolation_between_users(client, auth):
    s = make(client, auth)
    other = register_and_login(client, email="outra@example.com")
    assert client.get(f"/supplements/{s['id']}", headers=other).status_code == 404
    assert client.post(f"/supplements/{s['id']}/intake", json={}, headers=other).status_code == 404


def test_invalid_unit_rejected(client, auth):
    assert client.post("/supplements", json={**CREATINE, "unit": "kg"}, headers=auth).status_code == 422
