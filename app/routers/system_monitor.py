from __future__ import annotations

import os
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import ElectricityData, Equipment, Tag, User

router = APIRouter(prefix="/api/system-monitor", tags=["system-monitor"])


@router.get("/summary")
@router.get("/status")
def system_status(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    equipment_count = db.scalar(select(func.count(Equipment.id)).where(Equipment.is_deleted.is_(False))) or 0
    tag_count = db.scalar(select(func.count(Tag.id)).where(Tag.is_deleted.is_(False))) or 0
    data_count = db.scalar(select(func.count(ElectricityData.id))) or 0
    
    return success(
        {
            "environment": "production" if os.getenv("PROD") else "development",
            "equipment_count": equipment_count,
            "tag_count": tag_count,
            "data_count": data_count,
            "docs_enabled": True,
            "api_version": "1.0.0",
        }
    )
