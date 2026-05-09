from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EquipmentTreeBase(BaseModel):
    name: str
    parent_id: int | None = None
    remark: str | None = None


class EquipmentTreeCreate(EquipmentTreeBase):
    pass


class EquipmentTreeUpdate(BaseModel):
    name: str | None = None
    parent_id: int | None = None
    remark: str | None = None


class EquipmentTreeOut(EquipmentTreeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int

