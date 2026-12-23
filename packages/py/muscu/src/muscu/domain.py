from datetime import UTC, datetime

from muscu.schemas import RecordOut, SessionDetailOut, SetHistoryOut, StatsOut


def _timestamp(value: datetime) -> datetime:
    return value if value.tzinfo is not None else value.replace(tzinfo=UTC)


def _weight(value: float) -> str:
    return str(int(value)) if value.is_integer() else str(value)


def session_to_markdown(session: SessionDetailOut) -> str:
    lines = [f"# {session.title}", ""]
    if session.goal:
        lines.extend([f"**Objectif :** {session.goal}", ""])
    if session.scheduled_for is not None:
        lines.extend([f"**Planifiée :** {_timestamp(session.scheduled_for).isoformat()}", ""])
    for exercise in session.exercises:
        lines.extend(
            [
                f"## {exercise.name}",
                f"- Groupe musculaire : {exercise.muscle_group or 'non précisé'}",
                f"- Cible : {exercise.target_sets} séries × {exercise.target_reps} répétitions",
                f"- Charge cible : {_weight(exercise.target_weight) if exercise.target_weight is not None else 'libre'} kg",
                f"- Repos : {exercise.rest_seconds} s",
            ]
        )
        if exercise.notes:
            lines.append(f"- Note : {exercise.notes}")
        if exercise.sets:
            lines.append("- Séries enregistrées :")
            for entry in sorted(exercise.sets, key=lambda item: item.set_number):
                lines.append(
                    f"  - Série {entry.set_number} : {entry.reps} répétitions × {_weight(entry.weight)} kg "
                    f"({_timestamp(entry.completed_at).isoformat()})"
                )
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def compute_stats(sessions: list[SessionDetailOut]) -> StatsOut:
    history: list[SetHistoryOut] = []
    best: dict[str, RecordOut] = {}
    for session in sessions:
        for exercise in session.exercises:
            for entry in exercise.sets:
                completed_at = _timestamp(entry.completed_at)
                history.append(
                    SetHistoryOut(
                        id=entry.id,
                        session_title=session.title,
                        exercise_name=exercise.name,
                        set_number=entry.set_number,
                        reps=entry.reps,
                        weight=entry.weight,
                        completed_at=completed_at,
                    )
                )
                record = RecordOut(
                    exercise_name=exercise.name,
                    weight=entry.weight,
                    reps=entry.reps,
                    set_number=entry.set_number,
                    completed_at=completed_at,
                )
                current = best.get(exercise.name)
                if current is None or (record.weight, record.reps) > (current.weight, current.reps):
                    best[exercise.name] = record
    history.sort(key=lambda item: item.completed_at, reverse=True)
    return StatsOut(
        total_sessions=len(sessions),
        total_sets=len(history),
        total_volume=sum(item.reps * item.weight for item in history),
        records=sorted(best.values(), key=lambda item: item.exercise_name),
        recent_sets=history[:20],
    )
