import inspect
import json

import pytest
from db.models.muscu import Exercise, PushSubscription, SetEntry, TrainingSession

from worker.workflows.google_drive import (
    GoogleDriveExportInput,
    create_drive_file,
    load_export_state,
)
from worker.workflows.reminders import (
    PushSubscriptionData,
    delete_expired_push_subscription,
    load_push_subscriptions,
    send_iphone_push,
)
from env.muscu import env as muscu_env


@pytest.mark.asyncio
async def test_load_export_state_builds_session_detail(session_maker) -> None:
    async with session_maker() as db:
        session = TrainingSession(title="Jambes", goal="Force")
        db.add(session)
        await db.flush()
        exercise = Exercise(session_id=session.id, name="Squat", position=0)
        db.add(exercise)
        await db.flush()
        db.add(SetEntry(exercise_id=exercise.id, set_number=1, reps=6, weight=100))
        await db.commit()
        session_id = session.id

    state = await load_export_state(session_id)
    assert state.session is not None
    assert state.session.title == "Jambes"
    assert state.session.exercises[0].name == "Squat"
    assert state.session.exercises[0].sets[0].weight == 100
    assert state.already_exported is False


@pytest.mark.asyncio
async def test_create_drive_file_uses_connector_tool() -> None:
    class FakeConnector:
        def __init__(self) -> None:
            self.calls = []

        async def call_tool(self, tool_name, arguments):
            self.calls.append((tool_name, arguments))
            return {"content": [{"type": "text", "text": json.dumps({"id": "drive-123"})}]}

    connector = FakeConnector()
    file_id = await inspect.unwrap(create_drive_file)("Séance", "# Contenu", client=connector)

    assert file_id == "drive-123"
    assert connector.calls[0][0] == "create_file"
    assert connector.calls[0][1]["text_content"] == "# Contenu"


@pytest.mark.asyncio
async def test_push_subscriptions_are_loaded_and_expired_deleted(session_maker) -> None:
    async with session_maker() as db:
        subscription = PushSubscription(
            endpoint="https://example.com/push",
            p256dh="key",
            auth="auth",
        )
        db.add(subscription)
        await db.commit()
        subscription_id = subscription.id

    subscriptions = await load_push_subscriptions()
    assert len(subscriptions) == 1
    assert subscriptions[0].endpoint == "https://example.com/push"

    await delete_expired_push_subscription(subscription_id)
    assert await load_push_subscriptions() == []


@pytest.mark.asyncio
async def test_send_push_without_vapid_is_not_configured(monkeypatch) -> None:
    monkeypatch.setattr(muscu_env, "vapid_private_key", None)
    subscription = PushSubscriptionData(
        id=1,
        endpoint="https://example.com/push",
        p256dh="key",
        auth="auth",
    )

    assert await send_iphone_push(subscription, "Test") == "not_configured"


@pytest.mark.asyncio
async def test_google_drive_input_requires_session_id() -> None:
    with pytest.raises(ValueError):
        GoogleDriveExportInput.model_validate({})
