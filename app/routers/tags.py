from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, Tag, User
from app.schemas.tpm import TagCreate, TagOut, TagUpdate

router = APIRouter(prefix="/api/tags", tags=["tags"])


@router.get("")
def list_tags(
    keyword: str | None = None,
    equipment_id: int | None = None,
    tag_type: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(Tag).where(Tag.is_deleted.is_(False))
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where((Tag.name.like(like)) | (Tag.code.like(like)))
    if equipment_id:
        stmt = stmt.where(Tag.equipment_id == equipment_id)
    if tag_type:
        stmt = stmt.where(Tag.tag_type == tag_type)
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(Tag.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [_tag_out(db, row) for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_tag(payload: TagCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    _ensure_equipment_exists(db, payload.equipment_id)
    tag = Tag(**payload.model_dump())
    db.add(tag)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="点位编号已存在")
    db.refresh(tag)
    return success(_tag_out(db, tag))


@router.get("/{tag_id}")
def get_tag(tag_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(_tag_out(db, _get_tag_or_404(db, tag_id)))


@router.put("/{tag_id}")
def update_tag(tag_id: int, payload: TagUpdate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tag = _get_tag_or_404(db, tag_id)
    data = payload.model_dump(exclude_unset=True)
    if "equipment_id" in data:
        _ensure_equipment_exists(db, data["equipment_id"])
    for key, value in data.items():
        setattr(tag, key, value)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="点位编号已存在")
    db.refresh(tag)
    return success(_tag_out(db, tag))


@router.delete("/{tag_id}")
def delete_tag(tag_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    tag = _get_tag_or_404(db, tag_id)
    tag.is_deleted = True
    db.commit()
    return success({"id": tag_id})


def _get_tag_or_404(db: Session, tag_id: int) -> Tag:
    tag = db.get(Tag, tag_id)
    if tag is None or tag.is_deleted:
        raise HTTPException(status_code=404, detail="点位不存在")
    return tag


def _ensure_equipment_exists(db: Session, equipment_id: int) -> None:
    equipment = db.get(Equipment, equipment_id)
    if equipment is None or equipment.is_deleted:
        raise HTTPException(status_code=400, detail="关联设备不存在")


def _tag_out(db: Session, tag: Tag) -> dict:
    data = TagOut.model_validate(tag).model_dump()
    equipment = db.get(Equipment, tag.equipment_id)
    data["equipment_name"] = equipment.name if equipment else None
    return data
