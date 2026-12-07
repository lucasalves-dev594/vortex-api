from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..calculator import upcoming_occurrences
from ..database import get_db
from ..deps import get_owned
from ..models import IntakeLog, Reminder, Supplement, User
from ..schemas import ReminderCreate, ReminderOut, ReminderUpdate, UpcomingReminder
from ..security import get_current_user

router = APIRouter(prefix="/reminders", tags=["lembretes"])


@router.post("", response_model=ReminderOut, status_code=status.HTTP_201_CREATED)
def create_reminder(
    data: ReminderCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    get_owned(db, Supplement, data.supplement_id, user)
    reminder = Reminder(user_id=user.id, **data.model_dump())
    db.add(reminder)
    db.commit()
    db.refresh(reminder)
    return reminder


@router.get("", response_model=list[ReminderOut])
def list_reminders(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Reminder).where(Reminder.user_id == user.id).order_by(Reminder.time_of_day)
    ).all()


# Declarada antes de "/{reminder_id}" para não ser confundida com um id
@router.get("/upcoming", response_model=list[UpcomingReminder])
def upcoming(
    hours: int = Query(24, ge=1, le=168),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Próximas tomadas nas próximas `hours` horas. O app consulta isto (polling) para avisar."""
    tz = ZoneInfo(user.timezone)
    now = datetime.now(timezone.utc)
    reminders = db.scalars(
        select(Reminder).where(Reminder.user_id == user.id, Reminder.active.is_(True))
    ).all()
    supplements = {s.id: s for s in db.scalars(select(Supplement).where(Supplement.user_id == user.id))}

    # (reminder_id, data local) já confirmados nas últimas 48 h
    since = now - timedelta(hours=48)
    taken = set()
    for log in db.scalars(
        select(IntakeLog).where(
            IntakeLog.user_id == user.id,
            IntakeLog.reminder_id.is_not(None),
            IntakeLog.taken_at >= since,
        )
    ):
        taken_at = log.taken_at if log.taken_at.tzinfo else log.taken_at.replace(tzinfo=timezone.utc)
        taken.add((log.reminder_id, taken_at.astimezone(tz).date()))

    result = []
    for occ, r in upcoming_occurrences(reminders, tz, now, hours):
        s = supplements[r.supplement_id]
        result.append(
            UpcomingReminder(
                reminder_id=r.id,
                supplement_id=s.id,
                supplement_name=s.name,
                serving_size=s.serving_size,
                unit=s.unit,
                servings=r.servings,
                scheduled_at=occ,
                already_taken=(r.id, occ.date()) in taken,
            )
        )
    return result


@router.patch("/{reminder_id}", response_model=ReminderOut)
def update_reminder(
    reminder_id: int,
    data: ReminderUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    reminder = get_owned(db, Reminder, reminder_id, user)
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(reminder, field, value)
    db.commit()
    db.refresh(reminder)
    return reminder


@router.delete("/{reminder_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_reminder(
    reminder_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    db.delete(get_owned(db, Reminder, reminder_id, user))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
