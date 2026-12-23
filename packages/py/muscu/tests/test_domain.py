from datetime import UTC, datetime

from muscu.domain import compute_stats, session_to_markdown
from muscu.schemas import ExerciseOut, SessionDetailOut, SetOut


def make_session() -> SessionDetailOut:
    return SessionDetailOut(
        id=1,
        title="Haut du corps",
        goal="Force",
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
        exercises=[
            ExerciseOut(
                id=10,
                session_id=1,
                name="Développé couché",
                target_sets=3,
                target_reps=8,
                target_weight=60,
                sets=[
                    SetOut(
                        id=100,
                        exercise_id=10,
                        set_number=1,
                        reps=8,
                        weight=60,
                        completed_at=datetime(2026, 1, 2, tzinfo=UTC),
                    ),
                    SetOut(
                        id=101,
                        exercise_id=10,
                        set_number=2,
                        reps=10,
                        weight=65,
                        completed_at=datetime(2026, 1, 3, tzinfo=UTC),
                    ),
                ],
            )
        ],
    )


def test_compute_stats_tracks_volume_records_and_recent_sets() -> None:
    stats = compute_stats([make_session()])

    assert stats.total_sessions == 1
    assert stats.total_sets == 2
    assert stats.total_volume == 8 * 60 + 10 * 65
    assert stats.records[0].exercise_name == "Développé couché"
    assert stats.records[0].weight == 65
    assert stats.recent_sets[0].id == 101


def test_session_to_markdown_includes_targets_and_recorded_sets() -> None:
    markdown = session_to_markdown(make_session())

    assert "# Haut du corps" in markdown
    assert "Développé couché" in markdown
    assert "Série 2 : 10 répétitions × 65 kg" in markdown
