import re
from datetime import date, datetime, timezone
from typing import Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")
Unit = Literal["g", "mg", "mcg", "ml", "caps", "tabs"]


def _check_tz(value: str) -> str:
    try:
        ZoneInfo(value)
    except (ZoneInfoNotFoundError, ValueError):
        raise ValueError("Fuso horário inválido (ex.: America/Sao_Paulo)")
    return value


# ---------- Auth / usuário ----------
class UserCreate(BaseModel):
    email: EmailStr
    name: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=8, max_length=72)
    weight_kg: float | None = Field(default=None, gt=20, lt=400)


class UserUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    weight_kg: float | None = Field(default=None, gt=20, lt=400)
    timezone: str | None = None

    @field_validator("timezone")
    @classmethod
    def valid_tz(cls, v):
        return v if v is None else _check_tz(v)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: EmailStr
    name: str
    weight_kg: float | None
    timezone: str


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"


# ---------- Treinos ----------
class ExerciseIn(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    sets: int = Field(ge=1, le=100)
    reps: int = Field(ge=1, le=1000)
    weight_kg: float | None = Field(default=None, ge=0, le=1000)


class ExerciseOut(ExerciseIn):
    model_config = ConfigDict(from_attributes=True)
    id: int


class WorkoutCreate(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    performed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    duration_min: int | None = Field(default=None, ge=1, le=1440)
    notes: str | None = Field(default=None, max_length=2000)
    exercises: list[ExerciseIn] = []


class WorkoutUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=120)
    performed_at: datetime | None = None
    duration_min: int | None = Field(default=None, ge=1, le=1440)
    notes: str | None = Field(default=None, max_length=2000)
    exercises: list[ExerciseIn] | None = None  # se enviado, substitui a lista inteira


class WorkoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    title: str
    performed_at: datetime
    duration_min: int | None
    notes: str | None
    exercises: list[ExerciseOut]


# ---------- Suplementos ----------
class SupplementCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    serving_size: float = Field(gt=0)
    unit: Unit
    daily_servings: float = Field(default=1.0, gt=0, le=50)
    container_servings: float = Field(gt=0)
    servings_remaining: float | None = Field(default=None, ge=0)  # padrão: embalagem cheia
    price_brl: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=1000)


class SupplementUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    serving_size: float | None = Field(default=None, gt=0)
    unit: Unit | None = None
    daily_servings: float | None = Field(default=None, gt=0, le=50)
    container_servings: float | None = Field(default=None, gt=0)
    servings_remaining: float | None = Field(default=None, ge=0)
    price_brl: float | None = Field(default=None, ge=0)
    notes: str | None = Field(default=None, max_length=1000)


class SupplementOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    serving_size: float
    unit: str
    daily_servings: float
    container_servings: float
    servings_remaining: float
    price_brl: float | None
    notes: str | None


class StockOut(BaseModel):
    supplement_id: int
    servings_remaining: float
    days_remaining: float
    runs_out_on: date
    reorder_by: date
    low_stock: bool
    cost_per_serving: float | None
    cost_per_day: float | None
    cost_per_30_days: float | None


class IntakeCreate(BaseModel):
    servings: float = Field(default=1.0, gt=0, le=50)
    reminder_id: int | None = None
    taken_at: datetime | None = None


class IntakeOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    supplement_id: int
    reminder_id: int | None
    taken_at: datetime
    servings: float


# ---------- Lembretes ----------
def _check_days(days: list[int]) -> list[int]:
    if not days:
        raise ValueError("Informe ao menos um dia da semana")
    if any(d < 0 or d > 6 for d in days):
        raise ValueError("Dias devem ir de 0 (segunda) a 6 (domingo)")
    return sorted(set(days))


class ReminderCreate(BaseModel):
    supplement_id: int
    time_of_day: str = Field(description="HH:MM no fuso do usuário")
    days_of_week: list[int] = [0, 1, 2, 3, 4, 5, 6]
    servings: float = Field(default=1.0, gt=0, le=50)
    active: bool = True

    @field_validator("time_of_day")
    @classmethod
    def valid_time(cls, v):
        if not TIME_RE.match(v):
            raise ValueError("Use o formato HH:MM (ex.: 07:30)")
        return v

    @field_validator("days_of_week")
    @classmethod
    def valid_days(cls, v):
        return _check_days(v)


class ReminderUpdate(BaseModel):
    time_of_day: str | None = None
    days_of_week: list[int] | None = None
    servings: float | None = Field(default=None, gt=0, le=50)
    active: bool | None = None

    @field_validator("time_of_day")
    @classmethod
    def valid_time(cls, v):
        if v is not None and not TIME_RE.match(v):
            raise ValueError("Use o formato HH:MM (ex.: 07:30)")
        return v

    @field_validator("days_of_week")
    @classmethod
    def valid_days(cls, v):
        return v if v is None else _check_days(v)


class ReminderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    supplement_id: int
    time_of_day: str
    days_of_week: list[int]
    servings: float
    active: bool


class UpcomingReminder(BaseModel):
    reminder_id: int
    supplement_id: int
    supplement_name: str
    serving_size: float
    unit: str
    servings: float
    scheduled_at: datetime
    already_taken: bool


# ---------- Calculadora ----------
class DoseOut(BaseModel):
    supplement: str
    label: str
    weight_kg: float
    unit: str
    period: Literal["day", "dose"]
    dose_min: float | None
    dose_max: float | None
    daily_limit: float | None
    notes: list[str]
    disclaimer: str


class ReferenceItem(BaseModel):
    key: str
    label: str
