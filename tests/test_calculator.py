from app.calculator import dose_for


def test_creatine_fixed_range():
    d = dose_for("creatine", 80)
    assert (d["dose_min"], d["dose_max"], d["unit"], d["period"]) == (3.0, 5.0, "g", "day")


def test_caffeine_per_kg_with_daily_cap():
    assert dose_for("caffeine", 70)["dose_max"] == 210
    big = dose_for("caffeine", 150)
    assert big["dose_max"] == 400 and big["daily_limit"] == 400


def test_protein_range_and_gap():
    d = dose_for("protein", 80, diet_protein_g=100)
    assert (d["dose_min"], d["dose_max"]) == (112, 160)
    assert any("faltam de 12 a 60 g" in n for n in d["notes"])
    assert any("faltam de 0 a 0 g" in n for n in dose_for("protein", 80, diet_protein_g=200)["notes"])


def test_disclaimer_always_present():
    assert all(dose_for(k, 80)["disclaimer"] for k in ("creatine", "caffeine", "protein"))


def test_api_uses_profile_weight(client, auth):
    r = client.get("/calculator/dose?supplement=protein", headers=auth)
    assert r.status_code == 200 and r.json()["weight_kg"] == 80


def test_api_errors(client, auth):
    assert client.get("/calculator/dose?supplement=xyz", headers=auth).status_code == 404
    other = client.post(
        "/auth/register", json={"email": "sem@peso.com", "name": "S", "password": "senha-forte-123"}
    )
    tok = client.post("/auth/login", data={"username": "sem@peso.com", "password": "senha-forte-123"}).json()["access_token"]
    r = client.get("/calculator/dose?supplement=creatine", headers={"Authorization": f"Bearer {tok}"})
    assert r.status_code == 400
    assert client.get("/calculator/references", headers=auth).status_code == 200
