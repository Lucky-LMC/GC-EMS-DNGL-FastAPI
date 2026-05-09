from __future__ import annotations

from pydantic import BaseModel, ConfigDict


class EquipmentBase(BaseModel):
    code: str
    name: str
    equipment_tree_id: int | None = None
    space_id: int | None = None
    status: str = "running"
    location: str = ""
    remark: str | None = None


class EquipmentCreate(EquipmentBase):
    pass


class EquipmentUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    equipment_tree_id: int | None = None
    space_id: int | None = None
    status: str | None = None
    location: str | None = None
    remark: str | None = None


class EquipmentOut(EquipmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    space_name: str | None = None
    equipment_tree_name: str | None = None


class TagBase(BaseModel):
    code: str
    name: str
    tag_type: str = "electricity"
    unit: str = "kWh"
    equipment_id: int
    remark: str | None = None


class TagCreate(TagBase):
    pass


class TagUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    tag_type: str | None = None
    unit: str | None = None
    equipment_id: int | None = None
    remark: str | None = None


class TagOut(TagBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    equipment_name: str | None = None
