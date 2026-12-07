from fastapi import APIRouter, Depends, HTTPException, Query

from ..calculator import REFERENCES, dose_for
from ..models import User
from ..schemas import DoseOut, ReferenceItem
from ..security import get_current_user

router = APIRouter(prefix="/calculator", tags=["calculadora"])


@router.get("/references", response_model=list[ReferenceItem])
def references(user: User = Depends(get_current_user)):
    return [ReferenceItem(key=k, label=r.label) for k, r in REFERENCES.items()]


@router.get("/dose", response_model=DoseOut)
def dose(
    supplement: str = Query(description="creatine | caffeine | protein"),
    weight_kg: float | None = Query(default=None, gt=20, lt=400),
    diet_protein_g: float | None = Query(default=None, ge=0, le=1000),
    user: User = Depends(get_current_user),
):
    """Faixa de referência de dose por peso corporal. Sem `weight_kg`, usa o peso do perfil."""
    if supplement not in REFERENCES:
        raise HTTPException(
            status_code=404,
            detail=f"Suplemento desconhecido. Opções: {', '.join(REFERENCES)}",
        )
    weight = weight_kg or user.weight_kg
    if weight is None:
        raise HTTPException(
            status_code=400, detail="Informe weight_kg ou cadastre seu peso no perfil (PATCH /auth/me)"
        )
    return dose_for(supplement, weight, diet_protein_g)
