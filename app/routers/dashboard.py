from __future__ import annotations

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.session import get_db
from app.models.entities import ElectricityData, Equipment, Space, Tag, User

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/summary")
@router.get("/statistics/summary")
@router.get("/statistics/dashboard/summary")
@router.get("/statistics/dashboard")
def dashboard_summary(db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    equipment_count = db.scalar(select(func.count(Equipment.id)).where(Equipment.is_deleted.is_(False))) or 0
    total_electricity = db.scalar(select(func.sum(ElectricityData.tag_value))) or 0
    total_fee = round(float(total_electricity) * 0.7, 2)
    demand_peak = db.scalar(select(func.max(ElectricityData.tag_value))) or 0
    
    # Trend (Last 14 days)
    end_date = datetime.now()
    start_date = end_date - timedelta(days=13)
    trend_stmt = (
        select(ElectricityData.day, func.sum(ElectricityData.tag_value))
        .where(ElectricityData.log_time >= start_date)
        .group_by(ElectricityData.day)
        .order_by(ElectricityData.day)
    )
    trend_rows = db.execute(trend_stmt).all()
    trend = [{"bucket": row[0], "value": round(float(row[1] or 0), 2)} for row in trend_rows]
    
    # Ranking
    ranking_stmt = (
        select(Equipment.name, func.sum(ElectricityData.tag_value).label("total"))
        .join(ElectricityData, ElectricityData.equipment_id == Equipment.id)
        .where(Equipment.is_deleted.is_(False))
        .group_by(Equipment.id)
        .order_by(func.sum(ElectricityData.tag_value).desc())
        .limit(10)
    )
    ranking_rows = db.execute(ranking_stmt).all()
    ranking = [{"name": row[0], "value": round(float(row[1] or 0), 2)} for row in ranking_rows]
    
    return success(
        {
            "equipment_count": equipment_count,
            "total_electricity": round(float(total_electricity), 2),
            "total_fee": total_fee,
            "demand_peak": round(float(demand_peak), 2),
            "trend": trend,
            "ranking": ranking,
        }
    )


@router.get("/statistics/energy-ranking")
@router.get("/dashboard/statistics/ranking")
@router.get("/statistics/ranking")
def energy_ranking(
    space_id: int | None = None,
    equipment_id: int | None = None,
    tag_id: int | None = None,
    ranking_type: str = "equipment",
    metric: str = "total",
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = select(
        Equipment.id.label("equipment_id"),
        Equipment.name.label("equipment_name"),
        Space.id.label("space_id"),
        Space.name.label("space_name"),
        Tag.id.label("tag_id"),
        Tag.name.label("tag_name"),
        func.sum(ElectricityData.tag_value).label("total")
    ).join(ElectricityData, ElectricityData.equipment_id == Equipment.id) \
     .join(Tag, Tag.id == ElectricityData.tag_id) \
     .outerjoin(Space, Space.id == Equipment.space_id) \
     .where(Equipment.is_deleted.is_(False))

    if space_id: stmt = stmt.where(Equipment.space_id == space_id)
    if equipment_id: stmt = stmt.where(Equipment.id == equipment_id)
    if tag_id: stmt = stmt.where(Tag.id == tag_id)
    if start_time: stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time: stmt = stmt.where(ElectricityData.log_time <= end_time)

    stmt = stmt.group_by(Equipment.id, Tag.id).order_by(func.sum(ElectricityData.tag_value).desc())
    rows = db.execute(stmt).all()
    
    ranking_items = []
    for row in rows:
        ranking_items.append({
            "equipment_id": row.equipment_id,
            "equipment_name": row.equipment_name,
            "space_id": row.space_id,
            "space_name": row.space_name,
            "tag_id": row.tag_id,
            "tag_name": row.tag_name,
            "metric_value": round(float(row.total or 0), 2)
        })

    return success({
        "ranking": ranking_items,
        "items": ranking_items,
        "total": len(ranking_items),
        "page_size": 20,
        "time_range": {"start_time": start_time, "end_time": end_time},
        "scope": {"space_id": space_id, "equipment_id": equipment_id, "tag_id": tag_id},
        "total_value": round(sum(i["metric_value"] for i in ranking_items), 2)
    })


@router.get("/statistics/demand-analysis")
def demand_analysis(
    space_id: int | None = None,
    equipment_id: int | None = None,
    tag_id: int | None = None,
    granularity: str = "day",
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    # Simplified demand analysis: return trend and peak
    stmt = select(ElectricityData.day, func.max(ElectricityData.tag_value), func.avg(ElectricityData.tag_value), func.count()) \
           .join(Equipment, Equipment.id == ElectricityData.equipment_id) \
           .where(Equipment.is_deleted.is_(False))
    
    if space_id: stmt = stmt.where(Equipment.space_id == space_id)
    if equipment_id: stmt = stmt.where(Equipment.id == equipment_id)
    if tag_id: stmt = stmt.where(ElectricityData.tag_id == tag_id)
    if start_time: stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time: stmt = stmt.where(ElectricityData.log_time <= end_time)
    
    stmt = stmt.group_by(ElectricityData.day).order_by(ElectricityData.day)
    rows = db.execute(stmt).all()
    
    trend = []
    max_val = 0
    total_avg = 0
    total_count = 0
    for row in rows:
        v_max = float(row[1] or 0)
        v_avg = float(row[2] or 0)
        trend.append({"bucket": row[0], "peak": round(v_max, 2), "average": round(v_avg, 2)})
        if v_max > max_val: max_val = v_max
        total_avg += v_avg
        total_count += row[3]
    
    return success({
        "trend": trend,
        "items": trend,
        "total": len(trend),
        "page_size": 20,
        "time_range": {"start_time": start_time, "end_time": end_time},
        "scope": {"space_id": space_id, "equipment_id": equipment_id, "tag_id": tag_id},
        "peak_demand": round(max_val, 2),
        "average_demand": round(total_avg / len(rows) if rows else 0, 2),
        "sample_count": total_count,
        "demand_range": round(max_val, 2)
    })
