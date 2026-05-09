from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, Space, Tag, User
from app.schemas.tpm import EquipmentCreate, EquipmentOut, EquipmentUpdate

router = APIRouter(prefix="/api/equipments", tags=["equipments"])


@router.get("")
def list_equipments(
    keyword: str | None = None,
    space_id: int | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Equipment).where(Equipment.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where((Equipment.name.like(f"%{keyword}%")) | (Equipment.code.like(f"%{keyword}%")))
    if space_id:
        stmt = stmt.where(Equipment.space_id == space_id)
        
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Equipment.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_equipment_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_equipment(payload: EquipmentCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    existing = db.scalar(select(Equipment).where(Equipment.code == payload.code, Equipment.is_deleted.is_(False)))
    if existing:
        raise HTTPException(status_code=400, detail="设备编号已存在")
        
    row = Equipment(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(_equipment_out(db, row))


@router.get("/{id}")
def get_equipment(id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(_equipment_out(db, _get_eq_or_404(db, id)))


@router.put("/{id}")
def update_equipment(id: int, payload: EquipmentUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_eq_or_404(db, id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    return success(_equipment_out(db, row))


@router.delete("/{id}")
def delete_equipment(id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_eq_or_404(db, id)
    
    # Check for tags
    has_tags = db.scalar(select(func.count()).where(Tag.equipment_id == id, Tag.is_deleted.is_(False))) or 0
    if has_tags > 0:
        raise HTTPException(status_code=400, detail="Cannot delete equipment with tags")
        
    row.is_deleted = True
    db.commit()
    return success({"id": id})


def _get_eq_or_404(db: Session, id: int) -> Equipment:
    row = db.get(Equipment, id)
    if row is None or row.is_deleted:
        raise HTTPException(status_code=404, detail="设备不存在")
    return row


def _equipment_out(db: Session, row: Equipment) -> dict:
    data = EquipmentOut.model_validate(row).model_dump()
    if row.space_id:
        space = db.get(Space, row.space_id)
        data["space_name"] = space.name if space else None
    else:
        data["space_name"] = None
    return data
