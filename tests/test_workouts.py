from tests.conftest import register_and_login

PAYLOAD = {
    "title": "Peito e tríceps",
    "duration_min": 60,
    "exercises": [
        {"name": "Supino reto", "sets": 4, "reps": 8, "weight_kg": 60},
        {"name": "Tríceps corda", "sets": 3, "reps": 12},
    ],
}


def test_workout_crud(client, auth):
    r = client.post("/workouts", json=PAYLOAD, headers=auth)
    assert r.status_code == 201
    wid = r.json()["id"]
    assert len(r.json()["exercises"]) == 2

    assert len(client.get("/workouts", headers=auth).json()) == 1
    assert client.get(f"/workouts/{wid}", headers=auth).json()["title"] == "Peito e tríceps"

    r = client.patch(
        f"/workouts/{wid}",
        json={"title": "Push day", "exercises": [{"name": "Supino", "sets": 5, "reps": 5}]},
        headers=auth,
    )
    assert r.status_code == 200
    assert r.json()["title"] == "Push day" and len(r.json()["exercises"]) == 1

    assert client.delete(f"/workouts/{wid}", headers=auth).status_code == 204
    assert client.get(f"/workouts/{wid}", headers=auth).status_code == 404


def test_workout_validation(client, auth):
    bad = {"title": "x", "exercises": [{"name": "y", "sets": 0, "reps": 5}]}
    assert client.post("/workouts", json=bad, headers=auth).status_code == 422


def test_users_cannot_see_each_others_workouts(client, auth):
    wid = client.post("/workouts", json=PAYLOAD, headers=auth).json()["id"]
    other = register_and_login(client, email="outra@example.com")
    assert client.get(f"/workouts/{wid}", headers=other).status_code == 404
    assert client.delete(f"/workouts/{wid}", headers=other).status_code == 404
    assert client.get("/workouts", headers=other).json() == []
