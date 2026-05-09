from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import EnergyRate, EnergyType, User
from app.schemas.base import EnergyTypeCreate, EnergyTypeOut, EnergyTypeUpdate

router = APIRouter(prefix="/api/energy-types", tags=["energy-types"])


@router.get("")
def list_energy_types(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(EnergyType).where(EnergyType.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where((EnergyType.name.like(f"%{keyword}%")) | (EnergyType.code.like(f"%{keyword}%")))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(EnergyType.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_energy_type_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_energy_type(payload: EnergyTypeCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.scalar(select(EnergyType).where(EnergyType.code == payload.code, EnergyType.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=400, detail="能源编码已存在")
        
    row = EnergyType(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(_energy_type_out(db, row))


@router.get("/{id}")
def get_energy_type(id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(_energy_type_out(db, _get_type_or_404(db, id)))


@router.put("/{id}")
def update_energy_type(id: int, payload: EnergyTypeUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_type_or_404(db, id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    return success(_energy_type_out(db, row))


@router.delete("/{id}")
def delete_energy_type(id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_type_or_404(db, id)
    
    # Check for linked rates
    has_rates = db.scalar(select(func.count()).where(EnergyRate.energy_type_code == row.code, EnergyRate.is_deleted.is_(False))) or 0
    if has_rates > 0:
        raise HTTPException(status_code=400, detail="Cannot delete energy type with linked rates")
        
    row.is_deleted = True
    db.commit()
    return success({"id": id})


def _get_type_or_404(db: Session, id: int) -> EnergyType:
    row = db.get(EnergyType, id)
    if row is None or row.is_deleted:
        raise HTTPException(status_code=404, detail="能源类型不存在")
    return row


def _energy_type_out(db: Session, row: EnergyType) -> dict:
    data = EnergyTypeOut.model_validate(row).model_dump()
    data["rate_count"] = db.scalar(
        select(func.count()).where(EnergyRate.energy_type_code == row.code, EnergyRate.is_deleted.is_(False))
    ) or 0
    return data
