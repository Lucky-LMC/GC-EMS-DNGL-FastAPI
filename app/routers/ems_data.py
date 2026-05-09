from __future__ import annotations

from collections import Counter
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import get_current_user
from app.db.init_db import generate_demo_electricity_data
from app.db.session import get_db
from app.models.entities import ElectricityData, Equipment, Space, Tag, User
from app.schemas.ems import (
    ElectricityDataCreate,
    ElectricityDataOut,
    MockDataRequest,
    MonitoringParameterItem,
    MonitoringParameterSummaryOut,
    MonitoringTypeCount,
    TimeRangeOut,
)

router = APIRouter(prefix="/api/ems-data", tags=["ems-data"])


@router.get("/electricity")
def list_electricity_data(
    equipment_id: int | None = None,
    space_id: int | None = None,
    tag_id: int | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=500),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    stmt = _build_electricity_stmt(
        equipment_id=equipment_id,
        space_id=space_id,
        tag_id=tag_id,
        start_time=start_time,
        end_time=end_time,
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.scalars(stmt.order_by(ElectricityData.log_time.desc()).offset((page - 1) * page_size).limit(page_size)).all()
    return success(
        {
            "items": [ElectricityDataOut.model_validate(row).model_dump(mode="json") for row in rows],
            "total": total,
            "page": page,
            "page_size": page_size,
            "time_range": TimeRangeOut(start_time=start_time, end_time=end_time).model_dump(mode="json"),
            "scope": _build_scope(db, space_id=space_id, equipment_id=equipment_id, tag_id=tag_id),
        }
    )


@router.get("/monitoring-params")
@router.get("/monitoring-parameters")
def list_monitoring_params(
    keyword: str | None = None,
    equipment_id: int | None = None,
    space_id: int | None = None,
    tag_id: int | None = None,
    tag_type: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    offline_minutes: int = Query(default=120, ge=1, le=10080),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=200),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    period_start, period_end = _normalize_period(start_time, end_time)
    stmt = _build_monitoring_tag_stmt(
        keyword=keyword,
        equipment_id=equipment_id,
        space_id=space_id,
        tag_id=tag_id,
        tag_type=tag_type,
    )
    total = db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    rows = db.execute(stmt.order_by(Equipment.id, Tag.id).offset((page - 1) * page_size).limit(page_size)).all()

    tag_ids = [row.id for row in rows]
    latest_map = _load_latest_records(db, tag_ids)
    period_stats_map = _load_period_stats(db, tag_ids, period_start, period_end)
    threshold = datetime.now() - timedelta(minutes=offline_minutes)

    items = []
    for row in rows:
        latest = latest_map.get(row.id)
        period_stats = period_stats_map.get(row.id)
        items.append(
            MonitoringParameterItem(
                id=row.id,
                code=row.code,
                name=row.name,
                tag_type=row.tag_type,
                unit=row.unit,
                space_id=row.space_id,
                space_name=row.space_name,
                equipment_id=row.equipment_id,
                equipment_name=row.equipment_name,
                latest_value=None if latest is None else _round_number(latest.tag_value),
                latest_time=None if latest is None else latest.log_time,
                latest_day=None if latest is None else latest.day,
                period_records=0 if period_stats is None else int(period_stats.record_count or 0),
                period_total_value=0 if period_stats is None else _round_number(period_stats.total_value),
                period_average_value=0 if period_stats is None else _round_number(period_stats.average_value),
                period_peak_value=0 if period_stats is None else _round_number(period_stats.peak_value),
                status=_monitoring_status(None if latest is None else latest.log_time, threshold),
            ).model_dump(mode="json")
        )

    payload = {
        "items": items,
        "list": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "time_range": TimeRangeOut(start_time=period_start, end_time=period_end).model_dump(mode="json"),
        "scope": _build_scope(db, space_id=space_id, equipment_id=equipment_id, tag_id=tag_id),
    }
    return success(payload)


@router.get("/monitoring-params/summary")
@router.get("/monitoring-parameters/summary")
def monitoring_params_summary(
    keyword: str | None = None,
    equipment_id: int | None = None,
    space_id: int | None = None,
    tag_id: int | None = None,
    tag_type: str | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    offline_minutes: int = Query(default=120, ge=1, le=10080),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    period_start, period_end = _normalize_period(start_time, end_time)
    tag_rows = db.execute(
        _build_monitoring_tag_stmt(
            keyword=keyword,
            equipment_id=equipment_id,
            space_id=space_id,
            tag_id=tag_id,
            tag_type=tag_type,
        )
    ).all()
    tag_ids = [row.id for row in tag_rows]
    latest_map = _load_latest_records(db, tag_ids)
    threshold = datetime.now() - timedelta(minutes=offline_minutes)

    active_parameters = 0
    offline_parameters = 0
    no_data_parameters = 0
    latest_times: list[datetime] = []
    latest_values: list[float] = []
    for latest in latest_map.values():
        latest_times.append(latest.log_time)
        latest_values.append(float(latest.tag_value or 0))
        if latest.log_time >= threshold:
            active_parameters += 1
        else:
            offline_parameters += 1
    no_data_parameters = max(len(tag_ids) - len(latest_map), 0)

    period_summary = _load_period_summary(db, tag_ids, period_start, period_end)
    trend = _load_period_trend(db, tag_ids, period_start, period_end)
    tag_type_counts = Counter(row.tag_type for row in tag_rows)

    payload = MonitoringParameterSummaryOut(
        time_range=TimeRangeOut(start_time=period_start, end_time=period_end),
        total_parameters=len(tag_ids),
        total_equipment_count=len({row.equipment_id for row in tag_rows}),
        active_parameters=active_parameters,
        offline_parameters=offline_parameters,
        no_data_parameters=no_data_parameters,
        latest_data_time=max(latest_times) if latest_times else None,
        period_records=0 if period_summary is None else int(period_summary.record_count or 0),
        period_total_value=0 if period_summary is None else _round_number(period_summary.total_value),
        latest_value_total=round(sum(latest_values), 2),
        latest_value_avg=round((sum(latest_values) / len(latest_values)) if latest_values else 0, 2),
        latest_value_max=round(max(latest_values), 2) if latest_values else 0,
        latest_value_min=round(min(latest_values), 2) if latest_values else 0,
        by_tag_type=[
            MonitoringTypeCount(tag_type=current_tag_type, count=count)
            for current_tag_type, count in sorted(tag_type_counts.items())
        ],
    ).model_dump(mode="json")
    payload["trend"] = trend
    payload["scope"] = _build_scope(db, space_id=space_id, equipment_id=equipment_id, tag_id=tag_id)
    return success(payload)


@router.post("/electricity")
def create_electricity_data(
    payload: ElectricityDataCreate,
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
):
    tag = db.get(Tag, payload.tag_id)
    if tag is None or tag.is_deleted:
        raise HTTPException(status_code=400, detail="Tag does not exist")
    equipment = db.get(Equipment, tag.equipment_id)
    if equipment is None or equipment.is_deleted:
        raise HTTPException(status_code=400, detail="Equipment does not exist")
    row = ElectricityData(
        tag_id=tag.id,
        tag_name=tag.name,
        equipment_id=equipment.id,
        equipment_name=equipment.name,
        log_time=payload.log_time,
        tag_value=payload.tag_value,
        year=payload.log_time.year,
        month=payload.log_time.month,
        day=payload.log_time.strftime("%Y-%m-%d"),
        time=payload.log_time.strftime("%H:%M:%S"),
        year_month=payload.log_time.strftime("%Y-%m"),
        week=int(payload.log_time.strftime("%W")),
        day_of_week=payload.log_time.isoweekday(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return success(ElectricityDataOut.model_validate(row).model_dump(mode="json"))


@router.post("/mock")
def generate_mock_data(payload: MockDataRequest, db: Session = Depends(get_db), _: User = Depends(get_current_user)):
    days = max(1, min(payload.days, 90))
    created = generate_demo_electricity_data(db, days=days)
    return success({"created_count": created, "count": created, "days": days})


def _build_electricity_stmt(
    *,
    equipment_id: int | None = None,
    space_id: int | None = None,
    tag_id: int | None = None,
    start_time: datetime | None = None,
    end_time: datetime | None = None,
):
    stmt = (
        select(ElectricityData)
        .join(Tag, Tag.id == ElectricityData.tag_id)
        .join(Equipment, Equipment.id == ElectricityData.equipment_id)
        .where(Tag.is_deleted.is_(False), Equipment.is_deleted.is_(False))
    )
    if equipment_id is not None:
        stmt = stmt.where(ElectricityData.equipment_id == equipment_id)
    if space_id is not None:
        stmt = stmt.where(Equipment.space_id == space_id)
    if tag_id is not None:
        stmt = stmt.where(ElectricityData.tag_id == tag_id)
    if start_time is not None:
        stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time is not None:
        stmt = stmt.where(ElectricityData.log_time <= end_time)
    return stmt


def _build_monitoring_tag_stmt(
    *,
    keyword: str | None = None,
    equipment_id: int | None = None,
    space_id: int | None = None,
    tag_id: int | None = None,
    tag_type: str | None = None,
):
    stmt = (
        select(
            Tag.id.label("id"),
            Tag.code.label("code"),
            Tag.name.label("name"),
            Tag.tag_type.label("tag_type"),
            Tag.unit.label("unit"),
            Tag.equipment_id.label("equipment_id"),
            Equipment.name.label("equipment_name"),
            Equipment.space_id.label("space_id"),
            Space.name.label("space_name"),
        )
        .select_from(Tag)
        .join(Equipment, Equipment.id == Tag.equipment_id)
        .outerjoin(Space, Space.id == Equipment.space_id)
        .where(Tag.is_deleted.is_(False), Equipment.is_deleted.is_(False))
    )
    if keyword:
        like = f"%{keyword}%"
        stmt = stmt.where(
            (Tag.name.like(like))
            | (Tag.code.like(like))
            | (Equipment.name.like(like))
            | (Space.name.like(like))
        )
    if equipment_id is not None:
        stmt = stmt.where(Tag.equipment_id == equipment_id)
    if space_id is not None:
        stmt = stmt.where(Equipment.space_id == space_id)
    if tag_id is not None:
        stmt = stmt.where(Tag.id == tag_id)
    if tag_type:
        stmt = stmt.where(Tag.tag_type == tag_type)
    return stmt


def _load_latest_records(db: Session, tag_ids: list[int]) -> dict[int, object]:
    if not tag_ids:
        return {}
    latest_subquery = (
        select(
            ElectricityData.tag_id.label("tag_id"),
            func.max(ElectricityData.log_time).label("latest_time"),
        )
        .where(ElectricityData.tag_id.in_(tag_ids))
        .group_by(ElectricityData.tag_id)
        .subquery()
    )
    rows = db.execute(
        select(
            ElectricityData.tag_id,
            ElectricityData.log_time,
            ElectricityData.tag_value,
            ElectricityData.day,
        ).join(
            latest_subquery,
            and_(
                ElectricityData.tag_id == latest_subquery.c.tag_id,
                ElectricityData.log_time == latest_subquery.c.latest_time,
            ),
        )
    ).all()
    return {row.tag_id: row for row in rows}


def _load_period_stats(
    db: Session,
    tag_ids: list[int],
    start_time: datetime | None,
    end_time: datetime | None,
) -> dict[int, object]:
    if not tag_ids:
        return {}
    stmt = (
        select(
            ElectricityData.tag_id,
            func.count().label("record_count"),
            func.sum(ElectricityData.tag_value).label("total_value"),
            func.avg(ElectricityData.tag_value).label("average_value"),
            func.max(ElectricityData.tag_value).label("peak_value"),
        )
        .where(ElectricityData.tag_id.in_(tag_ids))
        .group_by(ElectricityData.tag_id)
    )
    if start_time is not None:
        stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time is not None:
        stmt = stmt.where(ElectricityData.log_time <= end_time)
    return {row.tag_id: row for row in db.execute(stmt).all()}


def _load_period_summary(
    db: Session,
    tag_ids: list[int],
    start_time: datetime | None,
    end_time: datetime | None,
):
    if not tag_ids:
        return None
    stmt = select(
        func.count().label("record_count"),
        func.sum(ElectricityData.tag_value).label("total_value"),
    ).where(ElectricityData.tag_id.in_(tag_ids))
    if start_time is not None:
        stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time is not None:
        stmt = stmt.where(ElectricityData.log_time <= end_time)
    return db.execute(stmt).one()


def _load_period_trend(
    db: Session,
    tag_ids: list[int],
    start_time: datetime | None,
    end_time: datetime | None,
) -> list[dict]:
    if not tag_ids:
        return []
    stmt = (
        select(
            ElectricityData.day.label("day"),
            func.sum(ElectricityData.tag_value).label("value"),
            func.count().label("record_count"),
        )
        .where(ElectricityData.tag_id.in_(tag_ids))
        .group_by(ElectricityData.day)
        .order_by(ElectricityData.day)
    )
    if start_time is not None:
        stmt = stmt.where(ElectricityData.log_time >= start_time)
    if end_time is not None:
        stmt = stmt.where(ElectricityData.log_time <= end_time)
    return [
        {
            "bucket": row.day,
            "value": _round_number(row.value),
            "record_count": int(row.record_count or 0),
        }
        for row in db.execute(stmt).all()
    ]


def _normalize_period(start_time: datetime | None, end_time: datetime | None) -> tuple[datetime | None, datetime | None]:
    if start_time is None and end_time is None:
        today = date.today()
        return datetime.combine(today, time.min), datetime.combine(today, time.max)
    return start_time, end_time


def _monitoring_status(latest_time: datetime | None, threshold: datetime) -> str:
    if latest_time is None:
        return "no_data"
    if latest_time >= threshold:
        return "online"
    return "offline"


def _build_scope(db: Session, *, space_id: int | None = None, equipment_id: int | None = None, tag_id: int | None = None) -> dict:
    scope = {
        "space_id": space_id,
        "space_name": None,
        "equipment_id": equipment_id,
        "equipment_name": None,
        "tag_id": tag_id,
        "tag_name": None,
    }
    if space_id is not None:
        space = db.get(Space, space_id)
        scope["space_name"] = None if space is None or space.is_deleted else space.name
    if equipment_id is not None:
        equipment = db.get(Equipment, equipment_id)
        scope["equipment_name"] = None if equipment is None or equipment.is_deleted else equipment.name
    if tag_id is not None:
        tag = db.get(Tag, tag_id)
        scope["tag_name"] = None if tag is None or tag.is_deleted else tag.name
    return scope


def _round_number(value) -> float:
    return round(float(value or 0), 2)
