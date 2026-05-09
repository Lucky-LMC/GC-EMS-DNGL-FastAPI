from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import ElectricityData, Equipment, User

router = APIRouter(prefix="/api/messages", tags=["messages"])


@router.get("/alerts")
def list_alerts(
    offline_minutes: int = Query(default=120, ge=1, le=10080),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    alerts: list[dict] = []
    fault_rows = db.scalars(
        select(Equipment).where(Equipment.is_deleted.is_(False), Equipment.status.in_(["fault", "maintenance"]))
    ).all()
    for equipment in fault_rows:
        alerts.append(
            {
                "category": "equipment",
                "level": "high" if equipment.status == "fault" else "medium",
                "title": f"{equipment.name} 状态异常",
                "status": equipment.status,
                "equipment_id": equipment.id,
            }
        )

    latest_subquery = (
        select(
            ElectricityData.equipment_id.label("equipment_id"),
            func.max(ElectricityData.log_time).label("latest_time"),
        )
        .group_by(ElectricityData.equipment_id)
        .subquery()
    )
    latest_rows = db.execute(
        select(Equipment.id, Equipment.name, latest_subquery.c.latest_time)
        .outerjoin(latest_subquery, latest_subquery.c.equipment_id == Equipment.id)
        .where(Equipment.is_deleted.is_(False))
    ).all()
    threshold = datetime.now() - timedelta(minutes=offline_minutes)
    for row in latest_rows:
        if row.latest_time is None or row.latest_time < threshold:
            alerts.append(
                {
                    "category": "data",
                    "level": "medium",
                    "title": f"{row.name} 数据离线",
                    "equipment_id": row.id,
                    "latest_data_time": None if row.latest_time is None else row.latest_time.isoformat(),
                }
            )

    return success(
        {
            "total": len(alerts),
            "high_count": sum(1 for alert in alerts if alert["level"] == "high"),
            "medium_count": sum(1 for alert in alerts if alert["level"] == "medium"),
            "items": alerts,
        }
    )
