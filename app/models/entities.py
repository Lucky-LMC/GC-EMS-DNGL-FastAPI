from __future__ import annotations

from datetime import UTC, date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, ForeignKey, Index, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(
        DateTime,
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
    )
    remark: Mapped[str | None] = mapped_column(Text, default=None)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


class User(TimestampMixin, Base):
    __tablename__ = "sys_user"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(256))
    real_name: Mapped[str] = mapped_column(String(64), default="")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    user_roles: Mapped[list["UserRole"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class Role(TimestampMixin, Base):
    __tablename__ = "sys_role"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64), index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    user_roles: Mapped[list["UserRole"]] = relationship(back_populates="role", cascade="all, delete-orphan")


class UserRole(TimestampMixin, Base):
    __tablename__ = "sys_user_role"
    __table_args__ = (UniqueConstraint("user_id", "role_id", name="uq_sys_user_role_user_role"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_user.id"), index=True)
    role_id: Mapped[int] = mapped_column(Integer, ForeignKey("sys_role.id"), index=True)
    user: Mapped[User] = relationship(back_populates="user_roles")
    role: Mapped[Role] = relationship(back_populates="user_roles")


class Space(TimestampMixin, Base):
    __tablename__ = "base_space"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("base_space.id"), default=None)


class EnergyType(TimestampMixin, Base):
    __tablename__ = "base_energy_type"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(64))
    unit: Mapped[str] = mapped_column(String(16), default="")


class EnergyRate(TimestampMixin, Base):
    __tablename__ = "base_energy_rate"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    energy_type_code: Mapped[str] = mapped_column(String(32), default="electricity")
    unit: Mapped[str] = mapped_column(String(16), default="kWh")
    valid_from: Mapped[date | None] = mapped_column(Date, default=None)
    valid_to: Mapped[date | None] = mapped_column(Date, default=None)
    details: Mapped[list["EnergyRateDetail"]] = relationship(back_populates="rate", cascade="all, delete-orphan")


class EnergyRateDetail(TimestampMixin, Base):
    __tablename__ = "base_energy_rate_detail"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    rate_id: Mapped[int] = mapped_column(Integer, ForeignKey("base_energy_rate.id"), index=True)
    period_type: Mapped[str] = mapped_column(String(32), default="flat")
    start_time: Mapped[str] = mapped_column(String(8), default="00:00")
    end_time: Mapped[str] = mapped_column(String(8), default="23:59")
    price: Mapped[float] = mapped_column(Float, default=0)
    rate: Mapped[EnergyRate] = relationship(back_populates="details")


class EquipmentTree(TimestampMixin, Base):
    __tablename__ = "tpm_equipment_tree"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), index=True)
    parent_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("tpm_equipment_tree.id"), default=None)


class Equipment(TimestampMixin, Base):
    __tablename__ = "tpm_equipment"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    equipment_tree_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("tpm_equipment_tree.id"), default=None)
    space_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("base_space.id"), default=None)
    status: Mapped[str] = mapped_column(String(32), default="running", index=True)
    location: Mapped[str] = mapped_column(String(120), default="")
    tags: Mapped[list["Tag"]] = relationship(back_populates="equipment", cascade="all, delete-orphan")


class Tag(TimestampMixin, Base):
    __tablename__ = "tpm_tag"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    tag_type: Mapped[str] = mapped_column(String(32), index=True)
    unit: Mapped[str] = mapped_column(String(16), default="")
    equipment_id: Mapped[int] = mapped_column(Integer, ForeignKey("tpm_equipment.id"), index=True)
    equipment: Mapped[Equipment] = relationship(back_populates="tags")


class RepairWorkOrder(TimestampMixin, Base):
    __tablename__ = "cmms_repair_work_order"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(120), index=True)
    equipment_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("tpm_equipment.id"), default=None, index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    priority: Mapped[str] = mapped_column(String(32), default="medium")
    assignee: Mapped[str] = mapped_column(String(64), default="")
    planned_date: Mapped[date | None] = mapped_column(Date, default=None)


class MaintenancePlan(TimestampMixin, Base):
    __tablename__ = "cmms_maintenance_plan"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    equipment_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("tpm_equipment.id"), default=None, index=True)
    cycle_days: Mapped[int] = mapped_column(Integer, default=30)
    status: Mapped[str] = mapped_column(String(32), default="enabled", index=True)
    assignee: Mapped[str] = mapped_column(String(64), default="")


class RepairOrder(TimestampMixin, Base):
    __tablename__ = "cmms_repair_order"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_no: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(String(120), index=True)
    description: Mapped[str] = mapped_column(Text, default="")
    equipment_id: Mapped[int] = mapped_column(Integer, ForeignKey("tpm_equipment.id"), index=True)
    space_id: Mapped[int | None] = mapped_column(Integer, ForeignKey("base_space.id"), default=None, index=True)
    priority: Mapped[str] = mapped_column(String(16), default="medium", index=True)
    status: Mapped[str] = mapped_column(String(32), default="pending", index=True)
    source: Mapped[str] = mapped_column(String(32), default="manual")
    reported_by: Mapped[str] = mapped_column(String(64), default="")
    assignee_name: Mapped[str] = mapped_column(String(64), default="")
    reported_at: Mapped[datetime] = mapped_column(DateTime, default=lambda: datetime.now(UTC), index=True)
    planned_start_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime, default=None)


class ElectricityData(Base):
    __tablename__ = "ems_data_electricity"
    __table_args__ = (
        Index("ix_ems_electricity_equipment_log_time", "equipment_id", "log_time"),
        Index("ix_ems_electricity_tag_log_time", "tag_id", "log_time"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    tag_id: Mapped[int] = mapped_column(Integer, ForeignKey("tpm_tag.id"), index=True)
    tag_name: Mapped[str] = mapped_column(String(120))
    equipment_id: Mapped[int] = mapped_column(Integer, ForeignKey("tpm_equipment.id"), index=True)
    equipment_name: Mapped[str] = mapped_column(String(120))
    log_time: Mapped[datetime] = mapped_column(DateTime, index=True)
    tag_value: Mapped[float] = mapped_column(Float, default=0)
    year: Mapped[int] = mapped_column(Integer, index=True)
    month: Mapped[int] = mapped_column(Integer, index=True)
    day: Mapped[str] = mapped_column(String(10), index=True)
    time: Mapped[str] = mapped_column(String(8))
    year_month: Mapped[str] = mapped_column(String(7), index=True)
    week: Mapped[int] = mapped_column(Integer, index=True)
    day_of_week: Mapped[int] = mapped_column(Integer)
