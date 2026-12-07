from datetime import datetime, timezone

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..calculator import stock_summary
from ..database import get_db
from ..deps import get_owned
from ..models import IntakeLog, Reminder, Supplement, User
from ..schemas import (
    IntakeCreate,
    IntakeOut,
    StockOut,
    SupplementCreate,
    SupplementOut,
    SupplementUpdate,
)
from ..security import get_current_user

router = APIRouter(prefix="/supplements", tags=["suplementos"])


@router.post("", response_model=SupplementOut, status_code=status.HTTP_201_CREATED)
def create_supplement(
    data: SupplementCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    values = data.model_dump()
    if values["servings_remaining"] is None:
        values["servings_remaining"] = values["container_servings"]
    supplement = Supplement(user_id=user.id, **values)
    db.add(supplement)
    db.commit()
    db.refresh(supplement)
    return supplement


@router.get("", response_model=list[SupplementOut])
def list_supplements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.scalars(
        select(Supplement).where(Supplement.user_id == user.id).order_by(Supplement.name)
    ).all()


@router.get("/{supplement_id}", response_model=SupplementOut)
def get_supplement(
    supplement_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_owned(db, Supplement, supplement_id, user)


@router.patch("/{supplement_id}", response_model=SupplementOut)
def update_supplement(
    supplement_id: int,
    data: SupplementUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    supplement = get_owned(db, Supplement, supplement_id, user)
    for field, value in data.model_dump(exclude_unset=True).items():
        if value is not None:
            setattr(supplement, field, value)
    db.commit()
    db.refresh(supplement)
    return supplement


@router.delete("/{supplement_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_supplement(
    supplement_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    db.delete(get_owned(db, Supplement, supplement_id, user))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/{supplement_id}/stock", response_model=StockOut)
def supplement_stock(
    supplement_id: int,
    lead_days: int = 7,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Quantos dias o estoque dura, quando acaba, quando repor e quanto custa por dia."""
    s = get_owned(db, Supplement, supplement_id, user)
    summary = stock_summary(
        s.servings_remaining,
        s.daily_servings,
        s.container_servings,
        s.price_brl,
        today=datetime.now(timezone.utc).date(),
        lead_days=max(lead_days, 0),
    )
    return StockOut(supplement_id=s.id, **summary)


@router.post(
    "/{supplement_id}/intake", response_model=IntakeOut, status_code=status.HTTP_201_CREATED
)
def log_intake(
    supplement_id: int,
    data: IntakeCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Registra que o usuário tomou o suplemento (confirmação explícita) e baixa o estoque."""
    s = get_owned(db, Supplement, supplement_id, user)
    if data.reminder_id is not None:
        get_owned(db, Reminder, data.reminder_id, user)
    log = IntakeLog(
        user_id=user.id,
        supplement_id=s.id,
        reminder_id=data.reminder_id,
        servings=data.servings,
        taken_at=data.taken_at or datetime.now(timezone.utc),
    )
    s.servings_remaining = max(0.0, s.servings_remaining - data.servings)
    db.add(log)
    db.commit()
    db.refresh(log)
    return log


@router.get("/{supplement_id}/intake", response_model=list[IntakeOut])
def list_intake(
    supplement_id: int,
    limit: int = 30,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    get_owned(db, Supplement, supplement_id, user)
    stmt = (
        select(IntakeLog)
        .where(IntakeLog.supplement_id == supplement_id, IntakeLog.user_id == user.id)
        .order_by(IntakeLog.taken_at.desc())
        .limit(min(max(limit, 1), 200))
    )
    return db.scalars(stmt).all()
