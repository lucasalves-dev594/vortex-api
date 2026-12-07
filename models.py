from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(100))
    password_hash: Mapped[str] = mapped_column(String(255))
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="America/Sao_Paulo")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Workout(Base):
    __tablename__ = "workouts"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    title: Mapped[str] = mapped_column(String(120))
    performed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    duration_min: Mapped[int | None] = mapped_column(Integer, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    exercises: Mapped[list[Exercise]] = relationship(
        back_populates="workout", cascade="all, delete-orphan", order_by="Exercise.id"
    )


class Exercise(Base):
    __tablename__ = "exercises"

    id: Mapped[int] = mapped_column(primary_key=True)
    workout_id: Mapped[int] = mapped_column(ForeignKey("workouts.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    sets: Mapped[int] = mapped_column(Integer)
    reps: Mapped[int] = mapped_column(Integer)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)

    workout: Mapped[Workout] = relationship(back_populates="exercises")


class Supplement(Base):
    __tablename__ = "supplements"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(120))
    serving_size: Mapped[float] = mapped_column(Float)  # tamanho de 1 porção
    unit: Mapped[str] = mapped_column(String(10))  # g, mg, mcg, ml, caps, tabs
    daily_servings: Mapped[float] = mapped_column(Float, default=1.0)
    container_servings: Mapped[float] = mapped_column(Float)  # porções por embalagem
    servings_remaining: Mapped[float] = mapped_column(Float)
    price_brl: Mapped[float | None] = mapped_column(Float, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)

    reminders: Mapped[list[Reminder]] = relationship(
        back_populates="supplement", cascade="all, delete-orphan"
    )
    intake_logs: Mapped[list[IntakeLog]] = relationship(
        back_populates="supplement", cascade="all, delete-orphan"
    )


class Reminder(Base):
    __tablename__ = "reminders"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    supplement_id: Mapped[int] = mapped_column(ForeignKey("supplements.id"), index=True)
    time_of_day: Mapped[str] = mapped_column(String(5))  # "HH:MM", no fuso do usuário
    days_of_week: Mapped[list] = mapped_column(JSON)  # 0=segunda ... 6=domingo
    servings: Mapped[float] = mapped_column(Float, default=1.0)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    supplement: Mapped[Supplement] = relationship(back_populates="reminders")


class IntakeLog(Base):
    __tablename__ = "intake_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    supplement_id: Mapped[int] = mapped_column(ForeignKey("supplements.id"), index=True)
    reminder_id: Mapped[int | None] = mapped_column(
        ForeignKey("reminders.id", ondelete="SET NULL"), nullable=True
    )
    taken_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    servings: Mapped[float] = mapped_column(Float, default=1.0)

    supplement: Mapped[Supplement] = relationship(back_populates="intake_logs")
