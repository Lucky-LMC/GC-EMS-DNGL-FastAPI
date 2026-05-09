from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session, selectinload

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import EnergyRate, EnergyRateDetail, User
from app.schemas.base import EnergyRateCreate, EnergyRateDetailCreate, EnergyRateOut, EnergyRateUpdate

router = APIRouter(prefix="/api/energy-rates", tags=["energy-rates"])


@router.get("")
def list_energy_rates(
    keyword: str | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(EnergyRate).options(selectinload(EnergyRate.details)).where(EnergyRate.is_deleted.is_(False))
    if keyword:
        stmt = stmt.where(EnergyRate.name.like(f"%{keyword}%"))
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(EnergyRate.id).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [EnergyRateOut.model_validate(row).model_dump(mode="json") for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
        }
    )


@router.post("")
def create_energy_rate(payload: EnergyRateCreate, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    data = payload.model_dump(exclude={"details"})
    rate = EnergyRate(**data)
    db.add(rate)
    db.flush()
    for detail in payload.details:
        db.add(EnergyRateDetail(rate_id=rate.id, **detail.model_dump()))
    db.commit()
    db.refresh(rate)
    return success(EnergyRateOut.model_validate(_get_rate_or_404(db, rate.id)).model_dump(mode="json"))


@router.get("/{rate_id}")
def get_energy_rate(rate_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    return success(EnergyRateOut.model_validate(_get_rate_or_404(db, rate_id)).model_dump(mode="json"))


@router.put("/{rate_id}")
def update_energy_rate(
    rate_id: int,
    payload: EnergyRateUpdate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    rate = _get_rate_or_404(db, rate_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(rate, key, value)
    db.commit()
    return success(EnergyRateOut.model_validate(_get_rate_or_404(db, rate_id)).model_dump(mode="json"))


@router.delete("/{rate_id}")
def delete_energy_rate(rate_id: int, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    rate = _get_rate_or_404(db, rate_id)
    rate.is_deleted = True
    db.commit()
    return success({"id": rate_id})


@router.post("/{rate_id}/details")
def create_energy_rate_detail(
    rate_id: int,
    payload: EnergyRateDetailCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    _get_rate_or_404(db, rate_id)
    detail = EnergyRateDetail(rate_id=rate_id, **payload.model_dump())
    db.add(detail)
    db.commit()
    return success(EnergyRateOut.model_validate(_get_rate_or_404(db, rate_id)).model_dump(mode="json"))


def _get_rate_or_404(db: Session, rate_id: int) -> EnergyRate:
    rate = db.scalar(
        select(EnergyRate)
        .options(selectinload(EnergyRate.details))
        .where(EnergyRate.id == rate_id, EnergyRate.is_deleted.is_(False))
    )
    if rate is None:
        raise HTTPException(status_code=404, detail="费率不存在")
    return rate
