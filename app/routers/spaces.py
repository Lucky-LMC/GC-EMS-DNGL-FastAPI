from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, Space, User
from app.schemas.base import SpaceCreate, SpaceOut, SpaceUpdate

router = APIRouter(prefix="/api/spaces", tags=["spaces"])


@router.get("")
def list_spaces(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Space).where(Space.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where(Space.name.like(f"%{keyword}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Space.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_space_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_space(payload: SpaceCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = Space(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(_space_out(db, row))


@router.get("/{space_id}")
def get_space(space_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(_space_out(db, _get_space_or_404(db, space_id)))


@router.put("/{space_id}")
def update_space(space_id: int, payload: SpaceUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_space_or_404(db, space_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    return success(_space_out(db, row))


@router.delete("/{space_id}")
def delete_space(space_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_space_or_404(db, space_id)
    
    # Check for children
    has_children = db.scalar(select(func.count()).where(Space.parent_id == space_id, Space.is_deleted.is_(False))) or 0
    if has_children > 0:
        raise HTTPException(status_code=400, detail="Cannot delete space with children")
        
    row.is_deleted = True
    db.commit()
    return success({"id": space_id})


def _get_space_or_404(db: Session, space_id: int) -> Space:
    row = db.get(Space, space_id)
    if row is None or row.is_deleted:
        raise HTTPException(status_code=404, detail="区域不存在")
    return row


def _space_out(db: Session, row: Space) -> dict:
    data = SpaceOut.model_validate(row).model_dump()
    if row.parent_id:
        parent = db.get(Space, row.parent_id)
        data["parent_name"] = parent.name if parent else None
    else:
        data["parent_name"] = None
        
    data["equipment_count"] = db.scalar(
        select(func.count()).where(Equipment.space_id == row.id, Equipment.is_deleted.is_(False))
    ) or 0
    return data
