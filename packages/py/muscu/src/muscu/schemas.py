from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field, field_validator

Level = Literal["debutant", "intermediaire", "avance"]


class ProfileIn(BaseModel):
    goal: str = Field(default="Prise de muscle", min_length=1, max_length=200)
    level: Level = "intermediaire"
    equipment: list[str] = Field(default_factory=list, max_length=30)
    constraints: str = Field(default="", max_length=2000)
    sessions_per_week: int = Field(default=3, ge=1, le=7)
    reminder_enabled: bool = True
    timezone: str = "Europe/Paris"


class ExerciseIn(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    muscle_group: str = Field(default="", max_length=100)
    target_sets: int = Field(default=3, ge=1, le=20)
    target_reps: int = Field(default=10, ge=1, le=100)
    target_weight: float | None = Field(default=None, ge=0, le=2000)
    rest_seconds: int = Field(default=90, ge=0, le=600)
    notes: str | None = Field(default=None, max_length=500)


class SessionIn(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    goal: str = Field(default="", max_length=200)
    scheduled_for: datetime | None = None
    exercises: list[ExerciseIn] = Field(min_length=1, max_length=12)


class GeneratedSession(SessionIn):
    safety_note: str = Field(default="Valide la séance avant de l’enregistrer.", max_length=500)


class SetIn(BaseModel):
    set_number: int = Field(ge=1, le=100)
    reps: int = Field(ge=0, le=1000)
    weight: float = Field(ge=0, le=2000)
    completed_at: datetime | None = None


class SetPatch(BaseModel):
    set_number: int | None = Field(default=None, ge=1, le=100)
    reps: int | None = Field(default=None, ge=0, le=1000)
    weight: float | None = Field(default=None, ge=0, le=2000)
    completed_at: datetime | None = None


class SetOut(BaseModel):
    id: int
    exercise_id: int
    set_number: int
    reps: int
    weight: float
    completed_at: datetime


class ExerciseOut(ExerciseIn):
    id: int
    session_id: int
    sets: list[SetOut] = Field(default_factory=list)


class SessionOut(SessionIn):
    id: int
    created_at: datetime
    drive_file_id: str | None = None
    drive_exported_at: datetime | None = None


class SessionDetailOut(SessionOut):
    exercises: list[ExerciseOut] = Field(default_factory=list)


class RecordOut(BaseModel):
    exercise_name: str
    weight: float
    reps: int
    set_number: int
    completed_at: datetime


class SetHistoryOut(BaseModel):
    id: int
    session_title: str
    exercise_name: str
    set_number: int
    reps: int
    weight: float
    completed_at: datetime


class StatsOut(BaseModel):
    total_sessions: int
    total_sets: int
    total_volume: float
    records: list[RecordOut]
    recent_sets: list[SetHistoryOut]


class PushKeys(BaseModel):
    p256dh: str = Field(min_length=1, max_length=200)
    auth: str = Field(min_length=1, max_length=200)


class PushSubscriptionIn(BaseModel):
    endpoint: str = Field(min_length=1, max_length=2000)
    keys: PushKeys
    user_agent: str | None = Field(default=None, max_length=500)

    @field_validator("endpoint")
    @classmethod
    def endpoint_must_be_https(cls, value: str) -> str:
        if not value.startswith("https://"):
            raise ValueError("endpoint doit utiliser HTTPS")
        return value


class PushPublicKeyOut(BaseModel):
    public_key: str


class ExportIn(BaseModel):
    session_id: int = Field(ge=1)


class ExportOut(BaseModel):
    execution_id: str
    status: str = "started"
