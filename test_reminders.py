from datetime import datetime, timezone
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from app.calculator import upcoming_occurrences

SP = ZoneInfo("America/Sao_Paulo")


def reminder(time_of_day, days, active=True):
    return SimpleNamespace(time_of_day=time_of_day, days_of_week=days, active=active)


# 2026-12-04 é sexta-feira (weekday 4). 12:00 UTC = 09:00 em São Paulo.
NOW = datetime(2026, 12, 4, 12, 0, tzinfo=timezone.utc)


def test_upcoming_respects_window_and_order():
    rs = [reminder("22:00", [4]), reminder("10:30", [4]), reminder("08:00", [4])]
    out = upcoming_occurrences(rs, SP, NOW, hours=24)
    assert [o.strftime("%H:%M") for o, _ in out] == ["10:30", "22:00"]  # 08:00 já passou hoje


def test_upcoming_rolls_to_next_day_and_skips_other_weekdays():
    rs = [reminder("08:00", [5]), reminder("08:00", [0])]  # sábado e segunda
    out = upcoming_occurrences(rs, SP, NOW, hours=24)
    assert len(out) == 1 and out[0][0].date().isoformat() == "2026-12-05"


def test_inactive_reminders_ignored():
    assert upcoming_occurrences([reminder("10:30", [4], active=False)], SP, NOW) == []


def test_api_reminder_flow_and_taken_flag(client, auth):
    s = client.post(
        "/supplements",
        json={"name": "Creatina", "serving_size": 3, "unit": "g", "container_servings": 100},
        headers=auth,
    ).json()
    r = client.post(
        "/reminders",
        json={"supplement_id": s["id"], "time_of_day": "08:00"},
        headers=auth,
    )
    assert r.status_code == 201
    rid = r.json()["id"]
    assert r.json()["days_of_week"] == [0, 1, 2, 3, 4, 5, 6]

    up = client.get("/reminders/upcoming?hours=48", headers=auth).json()
    assert len(up) >= 2 and all(u["supplement_name"] == "Creatina" for u in up)
    assert not any(u["already_taken"] for u in up)

    # confirma a tomada agora, vinculada ao lembrete
    assert client.post(
        f"/supplements/{s['id']}/intake", json={"reminder_id": rid}, headers=auth
    ).status_code == 201
    up = client.get("/reminders/upcoming?hours=48", headers=auth).json()
    today_local = datetime.now(SP).date().isoformat()
    todays = [u for u in up if u["scheduled_at"].startswith(today_local)]
    assert all(u["already_taken"] for u in todays)


def test_reminder_validation(client, auth):
    s = client.post(
        "/supplements",
        json={"name": "X", "serving_size": 1, "unit": "caps", "container_servings": 60},
        headers=auth,
    ).json()
    base = {"supplement_id": s["id"]}
    assert client.post("/reminders", json={**base, "time_of_day": "25:00"}, headers=auth).status_code == 422
    assert client.post("/reminders", json={**base, "time_of_day": "8:00"}, headers=auth).status_code == 422
    assert client.post("/reminders", json={**base, "time_of_day": "08:00", "days_of_week": [7]}, headers=auth).status_code == 422
    assert client.post("/reminders", json={"supplement_id": 999, "time_of_day": "08:00"}, headers=auth).status_code == 404
