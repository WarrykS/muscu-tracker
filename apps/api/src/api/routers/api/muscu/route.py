import json
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Annotated

from db.engine import get_session_maker
from db.models.muscu import Exercise, Profile, PushSubscription, SetEntry, TrainingSession
from env.muscu import env as muscu_env
from fastapi import APIRouter, Depends, HTTPException, Path, status
from mistralai_capabilities.workflows.client import start_workflow
from muscu.domain import compute_stats
from muscu.schemas import (
    ExportIn,
    ExportOut,
    GeneratedSession,
    ProfileIn,
    PushPublicKeyOut,
    PushSubscriptionIn,
    SessionDetailOut,
    SessionIn,
    SetIn,
    SetOut,
    SetPatch,
    StatsOut,
)
from muscu.vapid import public_key_from_private
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select
from utils.mistral import MistralNotConfiguredError, caller_mistral_client

router = APIRouter(tags=["muscu"])


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with get_session_maker()() as session:
        yield session


DbDep = Annotated[AsyncSession, Depends(get_db)]
SessionId = Annotated[int, Path(ge=1)]
ExerciseId = Annotated[int, Path(ge=1)]
SetId = Annotated[int, Path(ge=1)]
SubscriptionId = Annotated[int, Path(ge=1)]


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


async def _session_detail(session: TrainingSession, db: AsyncSession) -> SessionDetailOut:
    assert session.id is not None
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
    return SessionDetailOut(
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


@router.get("/profile")
async def get_profile(db: DbDep) -> ProfileIn:
    profile = await db.get(Profile, 1)
    if profile is None:
        return ProfileIn()
    return ProfileIn.model_validate(profile, from_attributes=True)


@router.put("/profile")
async def put_profile(payload: ProfileIn, db: DbDep) -> ProfileIn:
    profile = await db.get(Profile, 1)
    if profile is None:
        profile = Profile(id=1)
    for key, value in payload.model_dump().items():
        setattr(profile, key, value)
    profile.updated_at = datetime.now(UTC)
    db.add(profile)
    await db.commit()
    return payload


@router.post("/sessions/generate")
async def generate_session(profile: ProfileIn) -> GeneratedSession:
    try:
        client = caller_mistral_client()
    except MistralNotConfiguredError as error:
        raise HTTPException(status_code=503, detail="La génération Mistral n’est pas configurée.") from error
    system_prompt = """Tu es un coach de musculation prudent et précis.
Réponds uniquement avec un objet JSON valide, sans markdown ni texte autour.
Schéma attendu :
{
  "title": "string",
  "goal": "string",
  "scheduled_for": null,
  "exercises": [
    {
      "name": "string",
      "muscle_group": "string",
      "target_sets": 3,
      "target_reps": 10,
      "target_weight": null,
      "rest_seconds": 90,
      "notes": null
    }
  ],
  "safety_note": "string"
}
Règles : 3 à 6 exercices, uniquement le matériel disponible, adaptée au niveau.
Si des douleurs ou blessures sont indiquées, évite les mouvements concernés et recommande un avis médical.
Ne invente pas de poids : laisse target_weight à null quand il dépend du niveau de l’utilisateur.
"""
    user_prompt = (
        "Profil de l’utilisateur :\n"
        + json.dumps(profile.model_dump(mode="json"), ensure_ascii=False)
        + "\nGénère une séance de musculation pour cette semaine."
    )
    try:
        response = await client.chat.complete(
            model=muscu_env.muscu_model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.4,
        )
    except Exception as error:
        raise HTTPException(status_code=502, detail="La génération de la séance a échoué.") from error
    content = response.choices[0].message.content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, dict):
                parts.append(str(part.get("text", "")))
            else:
                parts.append(str(getattr(part, "text", "")))
        content = "".join(parts)
    if not isinstance(content, str):
        raise HTTPException(status_code=502, detail="Réponse Mistral invalide.")
    try:
        return GeneratedSession.model_validate(json.loads(content))
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=502, detail="La séance générée est invalide.") from error


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(payload: SessionIn, db: DbDep) -> SessionDetailOut:
    session = TrainingSession(
        title=payload.title,
        goal=payload.goal,
        scheduled_for=payload.scheduled_for,
        validated=True,
    )
    db.add(session)
    await db.flush()
    assert session.id is not None
    for position, exercise in enumerate(payload.exercises):
        db.add(
            Exercise(
                session_id=session.id,
                name=exercise.name,
                muscle_group=exercise.muscle_group,
                target_sets=exercise.target_sets,
                target_reps=exercise.target_reps,
                target_weight=exercise.target_weight,
                rest_seconds=exercise.rest_seconds,
                notes=exercise.notes,
                position=position,
            )
        )
    await db.commit()
    return await _session_detail(session, db)


@router.get("/sessions")
async def list_sessions(db: DbDep) -> list[SessionDetailOut]:
    sessions = list((await db.execute(select(TrainingSession).order_by(col(TrainingSession.created_at).desc()))).scalars())
    return [await _session_detail(session, db) for session in sessions]


@router.get("/sessions/{session_id}")
async def get_session(session_id: SessionId, db: DbDep) -> SessionDetailOut:
    session = await db.get(TrainingSession, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Séance introuvable.")
    return await _session_detail(session, db)


@router.post("/sessions/{session_id}/exercises/{exercise_id}/sets", status_code=status.HTTP_201_CREATED)
async def create_set(session_id: SessionId, exercise_id: ExerciseId, payload: SetIn, db: DbDep) -> SetOut:
    exercise = await db.get(Exercise, exercise_id)
    if exercise is None or exercise.session_id != session_id:
        raise HTTPException(status_code=404, detail="Exercice introuvable.")
    existing = await db.execute(
        select(SetEntry).where(col(SetEntry.exercise_id) == exercise_id, col(SetEntry.set_number) == payload.set_number)
    )
    if existing.scalars().first() is not None:
        raise HTTPException(status_code=409, detail="Cette série existe déjà.")
    entry = SetEntry(
        exercise_id=exercise_id,
        set_number=payload.set_number,
        reps=payload.reps,
        weight=payload.weight,
        completed_at=payload.completed_at or datetime.now(UTC),
    )
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return _set_out(entry)


@router.patch("/sets/{set_id}")
async def update_set(set_id: SetId, payload: SetPatch, db: DbDep) -> SetOut:
    entry = await db.get(SetEntry, set_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Série introuvable.")
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(entry, key, value)
    db.add(entry)
    await db.commit()
    await db.refresh(entry)
    return _set_out(entry)


@router.delete("/sets/{set_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_set(set_id: SetId, db: DbDep) -> None:
    entry = await db.get(SetEntry, set_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Série introuvable.")
    await db.delete(entry)
    await db.commit()


@router.get("/stats")
async def get_stats(db: DbDep) -> StatsOut:
    sessions = list((await db.execute(select(TrainingSession))).scalars())
    details = [await _session_detail(session, db) for session in sessions]
    return compute_stats(details)


@router.get("/push/public-key")
async def get_push_public_key() -> PushPublicKeyOut:
    if not muscu_env.vapid_private_key:
        raise HTTPException(status_code=503, detail="VAPID_PRIVATE_KEY n’est pas configuré.")
    try:
        return PushPublicKeyOut(public_key=public_key_from_private(muscu_env.vapid_private_key))
    except ValueError as error:
        raise HTTPException(status_code=500, detail="Clé VAPID invalide.") from error


@router.post("/push/subscriptions", status_code=status.HTTP_201_CREATED)
async def create_push_subscription(payload: PushSubscriptionIn, db: DbDep) -> dict[str, int]:
    existing = (
        await db.execute(select(PushSubscription).where(col(PushSubscription.endpoint) == payload.endpoint))
    ).scalars().first()
    if existing is not None:
        assert existing.id is not None
        existing.p256dh = payload.keys.p256dh
        existing.auth = payload.keys.auth
        existing.user_agent = payload.user_agent
        db.add(existing)
        await db.commit()
        return {"id": existing.id}
    subscription = PushSubscription(
        endpoint=payload.endpoint,
        p256dh=payload.keys.p256dh,
        auth=payload.keys.auth,
        user_agent=payload.user_agent,
    )
    db.add(subscription)
    await db.commit()
    await db.refresh(subscription)
    assert subscription.id is not None
    return {"id": subscription.id}


@router.delete("/push/subscriptions/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_push_subscription(subscription_id: SubscriptionId, db: DbDep) -> None:
    subscription = await db.get(PushSubscription, subscription_id)
    if subscription is None:
        raise HTTPException(status_code=404, detail="Abonnement introuvable.")
    await db.delete(subscription)
    await db.commit()


@router.post("/exports/google-drive")
async def export_google_drive(payload: ExportIn, db: DbDep) -> ExportOut:
    from worker.workflows.google_drive import GoogleDriveExportInput, GoogleDriveExportWorkflow

    session = await db.get(TrainingSession, payload.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Séance introuvable.")
    assert session.id is not None
    if session.drive_file_id:
        return ExportOut(execution_id=f"export-{session.id}", status="exported")
    run = await start_workflow(
        GoogleDriveExportWorkflow,
        GoogleDriveExportInput(session_id=session.id),
        wait_for_result=False,
        execution_id=f"google-drive-export-{session.id}",
    )
    return ExportOut(execution_id=run.execution_id)
