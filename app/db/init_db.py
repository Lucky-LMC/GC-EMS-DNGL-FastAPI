from __future__ import annotations

from datetime import date, datetime, timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.base import Base
from app.db.session import engine
from app.models.entities import (
    ElectricityData,
    EnergyRate,
    EnergyRateDetail,
    EnergyType,
    Equipment,
    EquipmentTree,
    Space,
    Tag,
    User,
)


def create_db_and_tables() -> None:
    Base.metadata.create_all(bind=engine)


def init_seed_data(db: Session) -> None:
    if db.scalar(select(User).where(User.username == "admin")) is None:
        db.add(User(username="admin", password_hash=hash_password("admin123"), real_name="系统管理员"))

    if db.scalar(select(Space).where(Space.name == "示范园区")) is None:
        db.add(Space(name="示范园区"))

    if db.scalar(select(EnergyType).where(EnergyType.code == "electricity")) is None:
        db.add(EnergyType(code="electricity", name="电", unit="kWh"))

    if db.scalar(select(EquipmentTree).where(EquipmentTree.name == "电力设备")) is None:
        db.add(EquipmentTree(name="电力设备"))

    db.flush()
    space = db.scalar(select(Space).where(Space.name == "示范园区"))
    tree = db.scalar(select(EquipmentTree).where(EquipmentTree.name == "电力设备"))

    if db.scalar(select(Equipment).where(Equipment.code == "EQ-001")) is None:
        db.add_all(
            [
                Equipment(code="EQ-001", name="一号配电柜", equipment_tree_id=tree.id, space_id=space.id, status="running", location="A 区"),
                Equipment(code="EQ-002", name="二号空压机", equipment_tree_id=tree.id, space_id=space.id, status="running", location="B 区"),
                Equipment(code="EQ-003", name="照明回路", equipment_tree_id=tree.id, space_id=space.id, status="stopped", location="办公区"),
            ]
        )

    db.flush()
    _ensure_electricity_tags(db)
    _ensure_default_rate(db)
    db.commit()


def _ensure_electricity_tags(db: Session) -> None:
    equipments = db.scalars(select(Equipment).where(Equipment.is_deleted.is_(False))).all()
    for equipment in equipments:
        code = f"{equipment.code}-KWH"
        if db.scalar(select(Tag).where(Tag.code == code)) is None:
            db.add(
                Tag(
                    code=code,
                    name=f"{equipment.name}电量",
                    tag_type="electricity",
                    unit="kWh",
                    equipment_id=equipment.id,
                )
            )


def _ensure_default_rate(db: Session) -> None:
    rate = db.scalar(select(EnergyRate).where(EnergyRate.name == "默认电价"))
    if rate is None:
        rate = EnergyRate(name="默认电价", energy_type_code="electricity", unit="kWh", valid_from=date.today())
        db.add(rate)
        db.flush()
        db.add_all(
            [
                EnergyRateDetail(rate_id=rate.id, period_type="valley", start_time="00:00", end_time="08:00", price=0.35),
                EnergyRateDetail(rate_id=rate.id, period_type="flat", start_time="08:00", end_time="18:00", price=0.65),
                EnergyRateDetail(rate_id=rate.id, period_type="peak", start_time="18:00", end_time="23:59", price=0.95),
            ]
        )


def ensure_demo_electricity_data(db: Session, days: int = 14) -> int:
    existing_count = db.scalar(select(func.count(ElectricityData.id))) or 0
    if existing_count:
        return 0
    return generate_demo_electricity_data(db, days=days)


def generate_demo_electricity_data(db: Session, days: int = 14, tag_ids: list[int] | None = None) -> int:
    days = max(1, min(days, 90))
    stmt = select(Tag).where(Tag.tag_type == "electricity", Tag.is_deleted.is_(False))
    if tag_ids:
        stmt = stmt.where(Tag.id.in_(tag_ids))
    tags = db.scalars(stmt).all()
    if not tags:
        return 0

    now = datetime.now().replace(minute=0, second=0, microsecond=0)
    rows: list[ElectricityData] = []
    for tag in tags:
        equipment = db.get(Equipment, tag.equipment_id)
        if equipment is None:
            continue
        latest_by_tag = db.scalar(select(func.max(ElectricityData.log_time)).where(ElectricityData.tag_id == tag.id))
        for hour_offset in range(days * 24):
            log_time = now - timedelta(hours=hour_offset)
            if latest_by_tag is not None and log_time <= latest_by_tag:
                continue
            base = 8 + (equipment.id * 3)
            day_factor = 1.25 if 8 <= log_time.hour <= 18 else 0.7
            value = round(base * day_factor + (hour_offset % 6) * 0.8, 2)
            rows.append(
                ElectricityData(
                    tag_id=tag.id,
                    tag_name=tag.name,
                    equipment_id=equipment.id,
                    equipment_name=equipment.name,
                    log_time=log_time,
                    tag_value=value,
                    year=log_time.year,
                    month=log_time.month,
                    day=log_time.strftime("%Y-%m-%d"),
                    time=log_time.strftime("%H:%M:%S"),
                    year_month=log_time.strftime("%Y-%m"),
                    week=int(log_time.strftime("%W")),
                    day_of_week=log_time.isoweekday(),
                )
            )
    db.add_all(rows)
    db.commit()
    return len(rows)
