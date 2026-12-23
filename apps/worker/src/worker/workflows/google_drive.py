import json
from datetime import timedelta

import mistralai.workflows as workflows
from mistralai.workflows import Depends
from mistralai.workflows.plugins.mistralai.connectors import (
    ConnectorClient,
    connector,
    uses_connectors,
)
from pydantic import BaseModel

from muscu.domain import session_to_markdown
from muscu.schemas import ExerciseOut, SessionDetailOut, SetOut

with workflows.workflow.unsafe.imports_passed_through():
    from db.engine import get_session_maker
    from db.models.muscu import Exercise, SetEntry, TrainingSession
    from sqlmodel import col, select

google_drive = connector("google_drive_mcp")


class GoogleDriveExportInput(BaseModel):
    session_id: int


class GoogleDriveExportOutput(BaseModel):
    session_id: int
    file_id: str | None = None
    status: str


class ExportState(BaseModel):
    session: SessionDetailOut | None = None
    already_exported: bool = False


def _set_out(entry: SetEntry) -> SetOut:
    assert entry.id is not None
    return SetOut(
        id=entry.id,
        exercise_id=entry.exercise_id,
        set_number=entry.set_number,
        reps=entry.reps,
        weight=entry.weight,
        completed_at=entry.completed_at,
    )


@workflows.activity(
    name="muscu-load-session-for-drive-export",
    start_to_close_timeout=timedelta(seconds=15),
    retry_policy_max_attempts=3,
)
async def load_export_state(session_id: int) -> ExportState:
    async with get_session_maker()() as db:
        session = await db.get(TrainingSession, session_id)
        if session is None:
            return ExportState()
        assert session.id is not None
        if session.drive_file_id:
            return ExportState(already_exported=True)
        exercises = list(
            (
                await db.execute(
                    select(Exercise)
                    .where(col(Exercise.session_id) == session.id)
                    .order_by(col(Exercise.position), col(Exercise.id))
                )
            ).scalars()
        )
        entries = list(
            (
                await db.execute(
                    select(SetEntry)
                    .join(Exercise, col(SetEntry.exercise_id) == col(Exercise.id))
                    .where(col(Exercise.session_id) == session.id)
                    .order_by(col(SetEntry.completed_at), col(SetEntry.id))
                )
            ).scalars()
        )
        by_exercise: dict[int, list[SetOut]] = {}
        for entry in entries:
            by_exercise.setdefault(entry.exercise_id, []).append(_set_out(entry))
        detail = SessionDetailOut(
            id=session.id,
            title=session.title,
            goal=session.goal,
            scheduled_for=session.scheduled_for,
            created_at=session.created_at,
            drive_file_id=session.drive_file_id,
            drive_exported_at=session.drive_exported_at,
            exercises=[
                {
                    **exercise.model_dump(),
                    "id": exercise.id,
                    "session_id": exercise.session_id,
                    "sets": by_exercise.get(exercise.id, []),
                }
                for exercise in exercises
            ],
        )
        return ExportState(session=detail)


@workflows.activity(
    name="muscu-create-google-drive-file",
    start_to_close_timeout=timedelta(seconds=30),
    retry_policy_max_attempts=1,
)
async def create_drive_file(
    title: str,
    content: str,
    client: ConnectorClient = Depends(google_drive),
) -> str:
    result = await client.call_tool(
        tool_name="create_file",
        arguments={
            "title": title,
            "text_content": content,
            "content_mime_type": "text/markdown",
            "disable_conversion_to_google_type": True,
        },
    )
    for item in result.get("content", []):
        if item.get("type") != "text":
            continue
        try:
            payload = json.loads(item.get("text", ""))
        except (TypeError, ValueError):
            continue
        candidates = payload if isinstance(payload, list) else [payload]
        for candidate in candidates:
            if isinstance(candidate, dict) and candidate.get("id"):
                return str(candidate["id"])
    raise workflows.WorkflowError("google_drive_file_id_missing", non_retryable=True)


@workflows.activity(
    name="muscu-mark-drive-exported",
    start_to_close_timeout=timedelta(seconds=15),
    retry_policy_max_attempts=3,
)
async def mark_drive_exported(session_id: int, file_id: str) -> None:
    from datetime import UTC, datetime

    async with get_session_maker()() as db:
        session = await db.get(TrainingSession, session_id)
        if session is None:
            raise workflows.WorkflowError("session_not_found", non_retryable=True)
        session.drive_file_id = file_id
        session.drive_exported_at = datetime.now(UTC)
        db.add(session)
        await db.commit()


@workflows.workflow.define(name="google_drive_export", on_behalf_of=True)
@uses_connectors(google_drive)
class GoogleDriveExportWorkflow:
    @workflows.workflow.entrypoint
    async def run(self, data: GoogleDriveExportInput) -> GoogleDriveExportOutput:
        state = await load_export_state(data.session_id)
        if state.session is None:
            raise workflows.WorkflowError("session_not_found", non_retryable=True)
        if state.already_exported:
            return GoogleDriveExportOutput(session_id=data.session_id, status="exported")
        session = state.session
        file_id = await create_drive_file(
            title=f"Muscu Tracker — {session.title}",
            content=session_to_markdown(session),
        )
        await mark_drive_exported(data.session_id, file_id)
        return GoogleDriveExportOutput(session_id=data.session_id, file_id=file_id, status="exported")
