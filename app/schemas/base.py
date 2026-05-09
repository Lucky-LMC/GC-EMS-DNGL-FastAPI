from __future__ import annotations

from datetime import date

from pydantic import BaseModel, ConfigDict


class EnergyRateDetailBase(BaseModel):
    period_type: str = "flat"
    start_time: str = "00:00"
    end_time: str = "23:59"
    price: float = 0
    remark: str | None = None


class EnergyRateDetailCreate(EnergyRateDetailBase):
    pass


class EnergyRateDetailOut(EnergyRateDetailBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    rate_id: int


class EnergyRateBase(BaseModel):
    name: str
    energy_type_code: str = "electricity"
    unit: str = "kWh"
    valid_from: date | None = None
    valid_to: date | None = None
    remark: str | None = None


class EnergyRateCreate(EnergyRateBase):
    details: list[EnergyRateDetailCreate] = []


class EnergyRateUpdate(BaseModel):
    name: str | None = None
    energy_type_code: str | None = None
    unit: str | None = None
    valid_from: date | None = None
    valid_to: date | None = None
    remark: str | None = None


class EnergyRateOut(EnergyRateBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
    details: list[EnergyRateDetailOut] = []


class SpaceBase(BaseModel):
    name: str
    parent_id: int | None = None
    remark: str | None = None


class SpaceCreate(SpaceBase):
    pass


class SpaceUpdate(BaseModel):
    name: str | None = None
    parent_id: int | None = None
    remark: str | None = None


class SpaceOut(SpaceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class EnergyTypeBase(BaseModel):
    code: str
    name: str
    unit: str = ""
    remark: str | None = None


class EnergyTypeCreate(EnergyTypeBase):
    pass


class EnergyTypeUpdate(BaseModel):
    code: str | None = None
    name: str | None = None
    unit: str | None = None
    remark: str | None = None


class EnergyTypeOut(EnergyTypeBase):
    model_config = ConfigDict(from_attributes=True)

    id: int
