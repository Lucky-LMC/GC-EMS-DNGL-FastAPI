from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import Equipment, User

router = APIRouter(prefix="/api/device-health", tags=["device-health"])


@router.get("/summary")
def health_summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    equipments = db.scalars(select(Equipment).where(Equipment.is_deleted.is_(False))).all()
    
    healthy_count = sum(1 for e in equipments if e.status == "running")
    warning_count = sum(1 for e in equipments if e.status in ("fault", "maintenance"))
    
    items = []
    for e in equipments:
        score = 100
        if e.status == "fault": score = 20
        elif e.status == "maintenance": score = 60
        items.append({
            "equipment_id": e.id,
            "equipment_name": e.name,
            "status": e.status,
            "health_score": score
        })
        
    return success(
        {
            "equipment_count": len(equipments),
            "healthy_count": healthy_count,
            "warning_count": warning_count,
            "items": items,
            "total": len(items),
            "page_size": 20
        }
    )
