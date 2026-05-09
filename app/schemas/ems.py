from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict


class ElectricityDataCreate(BaseModel):
    tag_id: int
    log_time: datetime
    tag_value: float


class ElectricityDataOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    tag_id: int
    tag_name: str
    equipment_id: int
    equipment_name: str
    log_time: datetime
    tag_value: float
    year: int
    month: int
    day: str
    time: str
    year_month: str
    week: int
    day_of_week: int


class MockDataRequest(BaseModel):
    days: int = 14


class TimeRangeOut(BaseModel):
    start_time: datetime | None = None
    end_time: datetime | None = None


class ElectricityRankingItem(BaseModel):
    rank: int
    ranking_type: Literal["equipment", "tag"]
    space_id: int | None = None
    space_name: str | None = None
    equipment_id: int | None = None
    equipment_name: str | None = None
    tag_id: int | None = None
    tag_name: str | None = None
    total_value: float
    average_value: float
    peak_value: float
    metric_value: float
    record_count: int
    proportion: float


class ElectricityRankingOut(BaseModel):
    ranking_type: Literal["equipment", "tag"]
    metric: Literal["total", "avg", "max"]
    time_range: TimeRangeOut
    total_value: float
    item_count: int
    items: list[ElectricityRankingItem]


class DemandTrendPoint(BaseModel):
    bucket: str
    start_time: datetime
    end_time: datetime
    peak_demand: float
    average_demand: float
    record_count: int


class DemandAnalysisOut(BaseModel):
    granularity: Literal["hour", "day", "month"]
    time_range: TimeRangeOut
    peak_demand: float
    peak_time: datetime | None = None
    valley_demand: float
    valley_time: datetime | None = None
    average_demand: float
    load_factor: float
    demand_range: float
    sample_count: int
    trend: list[DemandTrendPoint]


class MonitoringParameterItem(BaseModel):
    id: int
    code: str
    name: str
    tag_type: str
    unit: str
    space_id: int | None = None
    space_name: str | None = None
    equipment_id: int
    equipment_name: str | None = None
    latest_value: float | None = None
    latest_time: datetime | None = None
    latest_day: str | None = None
    period_records: int = 0
    period_total_value: float = 0
    period_average_value: float = 0
    period_peak_value: float = 0
    status: Literal["online", "offline", "no_data"]


class MonitoringTypeCount(BaseModel):
    tag_type: str
    count: int


class MonitoringParameterSummaryOut(BaseModel):
    time_range: TimeRangeOut
    total_parameters: int
    total_equipment_count: int
    active_parameters: int
    offline_parameters: int
    no_data_parameters: int
    latest_data_time: datetime | None = None
    period_records: int
    period_total_value: float
    latest_value_total: float
    latest_value_avg: float
    latest_value_max: float
    latest_value_min: float
    by_tag_type: list[MonitoringTypeCount]


class DashboardSummary(BaseModel):
    equipment_count: int
    tag_count: int
    today_electricity: float
    month_electricity: float
    year_electricity: float
    total_electricity: float
    ranking: list[dict]
    trend: list[dict]
    equipment_status: list[dict]
