from datetime import UTC, datetime

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel


def utc_now() -> datetime:
    return datetime.now(UTC)


class Profile(SQLModel, table=True):
    __tablename__ = "profiles"

    id: int | None = Field(default=None, primary_key=True)
    goal: str = Field(default="Prise de muscle", max_length=200)
    level: str = Field(default="intermediaire", max_length=30)
    equipment: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    constraints: str = Field(default="", max_length=2000)
    sessions_per_week: int = Field(default=3)
    reminder_enabled: bool = Field(default=True)
    timezone: str = Field(default="Europe/Paris", max_length=100)
    updated_at: datetime = Field(default_factory=utc_now)


class TrainingSession(SQLModel, table=True):
    __tablename__ = "training_sessions"

    id: int | None = Field(default=None, primary_key=True)
    title: str = Field(max_length=200)
    goal: str = Field(default="", max_length=200)
    scheduled_for: datetime | None = None
    validated: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utc_now)
    drive_file_id: str | None = Field(default=None, max_length=255)
    drive_exported_at: datetime | None = None


class Exercise(SQLModel, table=True):
    __tablename__ = "exercises"

    id: int | None = Field(default=None, primary_key=True)
    session_id: int = Field(foreign_key="training_sessions.id", index=True)
    name: str = Field(max_length=200)
    muscle_group: str = Field(default="", max_length=100)
    target_sets: int = Field(default=3)
    target_reps: int = Field(default=10)
    target_weight: float | None = None
    rest_seconds: int = Field(default=90)
    notes: str | None = Field(default=None, max_length=500)
    position: int = Field(default=0)


class SetEntry(SQLModel, table=True):
    __tablename__ = "set_entries"

    id: int | None = Field(default=None, primary_key=True)
    exercise_id: int = Field(foreign_key="exercises.id", index=True)
    set_number: int
    reps: int
    weight: float
    completed_at: datetime = Field(default_factory=utc_now, index=True)


class PushSubscription(SQLModel, table=True):
    __tablename__ = "push_subscriptions"

    id: int | None = Field(default=None, primary_key=True)
    endpoint: str = Field(unique=True, index=True, max_length=2000)
    p256dh: str = Field(max_length=200)
    auth: str = Field(max_length=200)
    user_agent: str | None = Field(default=None, max_length=500)
    created_at: datetime = Field(default_factory=utc_now)
