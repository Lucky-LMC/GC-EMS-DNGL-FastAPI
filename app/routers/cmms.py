from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, RepairOrder, Space, User
from app.schemas.cmms import RepairOrderCreate, RepairOrderOut, RepairOrderUpdate

router = APIRouter(prefix="/api/cmms", tags=["cmms"])


@router.get("/repair-orders")
def list_repair_orders(
    keyword: str | None = None,
    status: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(RepairOrder).where(RepairOrder.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where((RepairOrder.order_no.like(f"%{keyword}%")) | (RepairOrder.title.like(f"%{keyword}%")))
    if status:
        stmt = stmt.where(RepairOrder.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(RepairOrder.id.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_order_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("/repair-orders")
def create_repair_order(payload: RepairOrderCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    equipment = db.get(Equipment, payload.equipment_id)
    if equipment is None or equipment.is_deleted:
        raise HTTPException(status_code=400, detail="Equipment does not exist")
    
    if payload.space_id and payload.space_id != equipment.space_id:
        raise HTTPException(status_code=400, detail="Space does not match equipment")
        
    data = payload.model_dump()
    if data.get("reported_at") is None:
        data["reported_at"] = datetime.now()
    if data.get("space_id") is None:
        data["space_id"] = equipment.space_id
        
    row = RepairOrder(**data)
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(_order_out(db, row))


@router.get("/repair-orders/{order_id}")
def get_repair_order(order_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(_order_out(db, _get_order_or_404(db, order_id)))


@router.put("/repair-orders/{order_id}")
def update_repair_order(
    order_id: int,
    payload: RepairOrderUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    row = _get_order_or_404(db, order_id)
    data = payload.model_dump(exclude_unset=True)
    
    if "status" in data and data["status"] == "completed" and row.status != "completed":
        if "completed_at" not in data:
            data["completed_at"] = datetime.now()
            
    for key, value in data.items():
        setattr(row, key, value)
    db.commit()
    return success(_order_out(db, row))


@router.delete("/repair-orders/{order_id}")
def delete_repair_order(order_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    row = _get_order_or_404(db, order_id)
    row.is_deleted = True
    db.commit()
    return success({"id": order_id})


def _get_order_or_404(db: Session, order_id: int) -> RepairOrder:
    row = db.get(RepairOrder, order_id)
    if row is None or row.is_deleted:
        raise HTTPException(status_code=404, detail="Repair order not found")
    return row


def _order_out(db: Session, row: RepairOrder) -> dict:
    data = RepairOrderOut.model_validate(row).model_dump(mode="json")
    equipment = db.get(Equipment, row.equipment_id)
    if equipment:
        data["equipment_name"] = equipment.name
        if not data.get("space_name"):
            space = db.get(Space, equipment.space_id)
            data["space_name"] = space.name if space else None
            data["space_id"] = equipment.space_id
    if row.space_id:
        space = db.get(Space, row.space_id)
        data["space_name"] = space.name if space else None
    return data
