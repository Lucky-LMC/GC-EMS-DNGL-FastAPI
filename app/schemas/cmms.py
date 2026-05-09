from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class RepairOrderBase(BaseModel):
    order_no: str
    title: str
    description: str = ""
    equipment_id: int
    space_id: int | None = None
    priority: str = "medium"
    status: str = "pending"
    source: str = "manual"
    reported_by: str = ""
    assignee_name: str = ""
    reported_at: datetime | None = None
    planned_start_at: datetime | None = None
    completed_at: datetime | None = None
    remark: str | None = None


class RepairOrderCreate(RepairOrderBase):
    pass


class RepairOrderUpdate(BaseModel):
    order_no: str | None = None
    title: str | None = None
    description: str | None = None
    equipment_id: int | None = None
    space_id: int | None = None
    priority: str | None = None
    status: str | None = None
    source: str | None = None
    reported_by: str | None = None
    assignee_name: str | None = None
    reported_at: datetime | None = None
    planned_start_at: datetime | None = None
    completed_at: datetime | None = None
    remark: str | None = None


class RepairOrderOut(RepairOrderBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_name: str | None = None
    space_name: str | None = None

