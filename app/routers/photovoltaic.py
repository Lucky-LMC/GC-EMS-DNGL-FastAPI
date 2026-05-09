from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, ElectricityData, User

router = APIRouter(prefix="/api/photovoltaic", tags=["photovoltaic"])


@router.get("/summary")
def photovoltaic_summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    pv_stmt = select(Equipment).where(
        Equipment.is_deleted.is_(False),
        or_(
            Equipment.name.like("%光伏%"),
            Equipment.name.like("%PV%"),
            Equipment.code.like("%PV%"),
        ),
    )
    pv_equipments = db.scalars(pv_stmt).all()
    pv_ids = [equipment.id for equipment in pv_equipments]
    total_generation = 0.0
    if pv_ids:
        total_generation = round(
            float(
                db.scalar(select(func.sum(ElectricityData.tag_value)).where(ElectricityData.equipment_id.in_(pv_ids))) or 0
            ),
            2,
        )
    return success(
        {
            "station_count": len(pv_equipments),
            "equipment_count": len(pv_equipments),
            "total_generation": total_generation,
            "unit": "kWh",
            "items": [{"equipment_id": equipment.id, "equipment_name": equipment.name} for equipment in pv_equipments],
        }
    )
