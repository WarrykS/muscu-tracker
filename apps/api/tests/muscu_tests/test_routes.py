import json

from api.routers.api.muscu import route
from env.muscu import env as muscu_env
from fastapi.testclient import TestClient
from muscu.vapid import generate_vapid_key_pair, public_key_from_private


def test_profile_round_trip(client: TestClient) -> None:
    payload = {
        "goal": "Force",
        "level": "avance",
        "equipment": ["barre", "banc"],
        "constraints": "épaule gauche",
        "sessions_per_week": 4,
        "reminder_enabled": True,
        "timezone": "Europe/Paris",
    }

    assert client.put("/api/muscu/profile", json=payload).status_code == 200
    assert client.get("/api/muscu/profile").json() == payload


def test_session_sets_and_stats_flow(client: TestClient) -> None:
    session = client.post(
        "/api/muscu/sessions",
        json={
            "title": "Haut du corps",
            "goal": "Force",
            "exercises": [
                {
                    "name": "Développé couché",
                    "target_sets": 3,
                    "target_reps": 8,
                    "target_weight": 60,
                    "rest_seconds": 90,
                }
            ],
        },
    )
    assert session.status_code == 201
    session_id = session.json()["id"]
    exercise_id = session.json()["exercises"][0]["id"]

    created = client.post(
        f"/api/muscu/sessions/{session_id}/exercises/{exercise_id}/sets",
        json={"set_number": 1, "reps": 8, "weight": 60},
    )
    assert created.status_code == 201
    set_id = created.json()["id"]

    duplicate = client.post(
        f"/api/muscu/sessions/{session_id}/exercises/{exercise_id}/sets",
        json={"set_number": 1, "reps": 8, "weight": 60},
    )
    assert duplicate.status_code == 409

    stats = client.get("/api/muscu/stats").json()
    assert stats["total_sets"] == 1
    assert stats["total_volume"] == 480
    assert stats["records"][0]["weight"] == 60

    updated = client.patch(f"/api/muscu/sets/{set_id}", json={"weight": 65, "reps": 10})
    assert updated.status_code == 200
    assert updated.json()["weight"] == 65

    assert client.delete(f"/api/muscu/sets/{set_id}").status_code == 204
    assert client.get("/api/muscu/stats").json()["total_sets"] == 0


def test_generate_session_parses_structured_model_output(
    client: TestClient, monkeypatch
) -> None:
    generated = {
        "title": "Séance complète",
        "goal": "Force",
        "scheduled_for": None,
        "exercises": [
            {
                "name": "Squat",
                "muscle_group": "jambes",
                "target_sets": 4,
                "target_reps": 6,
                "target_weight": None,
                "rest_seconds": 120,
                "notes": None,
            }
        ],
        "safety_note": "Valide avant enregistrement.",
    }

    class FakeMessage:
        content = json.dumps(generated)

    class FakeChoice:
        message = FakeMessage()

    class FakeResponse:
        choices = [FakeChoice()]

    class FakeChat:
        async def complete(self, **kwargs):
            return FakeResponse()

    class FakeClient:
        chat = FakeChat()

    monkeypatch.setattr(route, "caller_mistral_client", lambda: FakeClient())

    response = client.post(
        "/api/muscu/sessions/generate",
        json={"goal": "Force", "level": "intermediaire", "equipment": ["barre"]},
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Séance complète"
    assert response.json()["exercises"][0]["name"] == "Squat"


def test_push_subscription_requires_https(client: TestClient) -> None:
    invalid = client.post(
        "/api/muscu/push/subscriptions",
        json={
            "endpoint": "http://example.com/push",
            "keys": {"p256dh": "key", "auth": "auth"},
        },
    )
    assert invalid.status_code == 422

    valid = client.post(
        "/api/muscu/push/subscriptions",
        json={
            "endpoint": "https://example.com/push",
            "keys": {"p256dh": "key", "auth": "auth"},
        },
    )
    assert valid.status_code == 201


def test_push_public_key_uses_configured_vapid_key(
    client: TestClient, monkeypatch
) -> None:
    monkeypatch.setattr(muscu_env, "vapid_private_key", None)
    assert client.get("/api/muscu/push/public-key").status_code == 503

    private_pem, public_key = generate_vapid_key_pair()
    monkeypatch.setattr(muscu_env, "vapid_private_key", private_pem)
    response = client.get("/api/muscu/push/public-key")
    assert response.status_code == 200
    assert response.json()["public_key"] == public_key_from_private(private_pem)
