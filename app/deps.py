from fastapi import HTTPException
from sqlalchemy.orm import Session

from .models import User


def get_owned(db: Session, model, obj_id: int, user: User):
    """Busca um registro do usuário; 404 se não existir ou for de outra pessoa."""
    obj = db.get(model, obj_id)
    if obj is None or obj.user_id != user.id:
        raise HTTPException(status_code=404, detail=f"{model.__name__} não encontrado")
    return obj
