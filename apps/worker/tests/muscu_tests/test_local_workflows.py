import asyncio
from datetime import timedelta

import mistralai.workflows as workflows
import pytest
from db.models.muscu import TrainingSession
from mistralai.workflows.testing import create_test_worker

from worker.workflows.google_drive import (
    GoogleDriveExportWorkflow,
    load_export_state,
    mark_drive_exported,
)
from worker.workflows.reminders import (
    IphoneRemindersWorkflow,
    delete_expired_push_subscription,
    load_push_subscriptions,
    send_iphone_push,
)

EXECUTION_TIMEOUT = timedelta(seconds=10)


@workflows.activity(
    name="muscu-create-google-drive-file",
    start_to_close_timeout=timedelta(seconds=5),
)
async def fake_create_drive_file(title: str, content: str) -> str:
    return "drive-test"


@pytest.mark.asyncio
async def test_reminders_workflow_runs_locally(temporal_env, session_maker) -> None:
    async with create_test_worker(
        temporal_env,
        workflows=[IphoneRemindersWorkflow],
        activities=[
            load_push_subscriptions,
            send_iphone_push,
            delete_expired_push_subscription,
        ],
    ):
        handle = await temporal_env.client.start_workflow(
            "iphone_reminders",
            {"message": "Test"},
            id="test-reminders",
            task_queue="test-task-queue",
            execution_timeout=EXECUTION_TIMEOUT,
        )
        result = await asyncio.wait_for(handle.result(), timeout=15)

    assert result["total"] == 0


@pytest.mark.asyncio
async def test_google_drive_workflow_runs_locally(temporal_env, session_maker) -> None:
    async with session_maker() as db:
        session = TrainingSession(title="Séance test", goal="Force")
        db.add(session)
        await db.flush()
        session_id = session.id
        await db.commit()

    async with create_test_worker(
        temporal_env,
        workflows=[GoogleDriveExportWorkflow],
        activities=[load_export_state, fake_create_drive_file, mark_drive_exported],
    ):
        handle = await temporal_env.client.start_workflow(
            "google_drive_export",
            {"session_id": session_id},
            id="test-google-drive-export",
            task_queue="test-task-queue",
            execution_timeout=EXECUTION_TIMEOUT,
        )
        result = await asyncio.wait_for(handle.result(), timeout=15)

    assert result["status"] == "exported"
    assert result["file_id"] == "drive-test"
