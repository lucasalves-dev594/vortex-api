from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_owned
from ..models import Exercise, User, Workout
from ..schemas import WorkoutCreate, WorkoutOut, WorkoutUpdate
from ..security import get_current_user

router = APIRouter(prefix="/workouts", tags=["treinos"])


@router.post("", response_model=WorkoutOut, status_code=status.HTTP_201_CREATED)
def create_workout(
    data: WorkoutCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    workout = Workout(
        user_id=user.id,
        title=data.title,
        performed_at=data.performed_at,
        duration_min=data.duration_min,
        notes=data.notes,
        exercises=[Exercise(**e.model_dump()) for e in data.exercises],
    )
    db.add(workout)
    db.commit()
    db.refresh(workout)
    return workout


@router.get("", response_model=list[WorkoutOut])
def list_workouts(
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    stmt = (
        select(Workout)
        .where(Workout.user_id == user.id)
        .order_by(Workout.performed_at.desc(), Workout.id.desc())
        .limit(limit)
        .offset(offset)
    )
    return db.scalars(stmt).all()


@router.get("/{workout_id}", response_model=WorkoutOut)
def get_workout(
    workout_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    return get_owned(db, Workout, workout_id, user)


@router.patch("/{workout_id}", response_model=WorkoutOut)
def update_workout(
    workout_id: int,
    data: WorkoutUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    workout = get_owned(db, Workout, workout_id, user)
    changes = data.model_dump(exclude_unset=True)
    exercises = changes.pop("exercises", None)
    for field, value in changes.items():
        setattr(workout, field, value)
    if exercises is not None:
        workout.exercises = [Exercise(**e) for e in exercises]
    db.commit()
    db.refresh(workout)
    return workout


@router.delete("/{workout_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_workout(
    workout_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)
):
    db.delete(get_owned(db, Workout, workout_id, user))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
