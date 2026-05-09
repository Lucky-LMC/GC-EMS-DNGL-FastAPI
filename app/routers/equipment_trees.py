from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import EquipmentTree, User
from app.schemas.equipment_tree import EquipmentTreeCreate, EquipmentTreeOut, EquipmentTreeUpdate

router = APIRouter(prefix="/api/equipment-trees", tags=["equipment-trees"])


@router.get("")
def list_equipment_trees(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(EquipmentTree).where(EquipmentTree.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where(EquipmentTree.name.like(f"%{keyword}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(EquipmentTree.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [EquipmentTreeOut.model_validate(row).model_dump() for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_equipment_tree(
    payload: EquipmentTreeCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    row = EquipmentTree(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(EquipmentTreeOut.model_validate(row).model_dump())


@router.get("/{tree_id}")
def get_equipment_tree(tree_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_tree_or_404(db, tree_id)
    return success(EquipmentTreeOut.model_validate(row).model_dump())


@router.put("/{tree_id}")
def update_equipment_tree(
    tree_id: int,
    payload: EquipmentTreeUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    row = _get_tree_or_404(db, tree_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(row, key, value)
    db.commit()
    db.refresh(row)
    return success(EquipmentTreeOut.model_validate(row).model_dump())


@router.delete("/{tree_id}")
def delete_equipment_tree(tree_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_tree_or_404(db, tree_id)
    row.is_deleted = True
    db.commit()
    return success({"id": tree_id})


def _get_tree_or_404(db: Session, tree_id: int) -> EquipmentTree:
    row = db.get(EquipmentTree, tree_id)
    if row is None or row.is_deleted:
        raise HTTPException(status_code=404, detail="设备分类不存在")
    return row
