from __future__ import annotations

from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from conftest import admin_headers, assert_page, assert_success_response, first_success, unique_code


def _create_space(
    client: TestClient,
    headers: dict[str, str],
    request: pytest.FixtureRequest,
) -> dict:
    return assert_success_response(
        client.post(
            "/api/spaces",
            json={"name": unique_code("SPACE-EMS", request)},
            headers=headers,
        )
    )


def _create_equipment_and_tag(
    client: TestClient,
    headers: dict[str, str],
    request: pytest.FixtureRequest,
    *,
    space_id: int | None = None,
) -> tuple[dict, dict]:
    equipment = assert_success_response(
        client.post(
            "/api/equipments",
            json={
                "code": unique_code("EQ-EMS", request),
                "name": "EMS test equipment",
                "status": "running",
                "location": "EMS test area",
                "space_id": space_id,
            },
            headers=headers,
        )
    )
    tag = assert_success_response(
        client.post(
            "/api/tags",
            json={
                "code": unique_code("TAG-EMS", request),
                "name": "EMS test electricity",
                "tag_type": "electricity",
                "unit": "kWh",
                "equipment_id": equipment["id"],
            },
            headers=headers,
        )
    )
    return equipment, tag


def _generated_count(data) -> int:
    if isinstance(data, int):
        return data
    if isinstance(data, dict):
        for key in ("created_count", "generated_count", "count", "total"):
            if key in data:
                return int(data[key])
    pytest.fail(f"Mock generation response does not expose a generated count: {data!r}")


def test_mock_electricity_data_generation_and_query(
    client: TestClient,
    request: pytest.FixtureRequest,
) -> None:
    headers = admin_headers(client)
    equipment, tag = _create_equipment_and_tag(client, headers, request)

    _, generated = first_success(
        client,
        "POST",
        [
            "/api/ems-data/mock",
            "/api/ems-data/generate",
            "/api/ems-data/mock-data",
        ],
        json={"days": 1},
        headers=headers,
    )
    assert _generated_count(generated) > 0

    end_time = datetime.now() + timedelta(hours=1)
    start_time = end_time - timedelta(days=2)
    _, page = first_success(
        client,
        "GET",
        [
            "/api/ems-data/electricity",
            "/api/ems-data",
        ],
        params={
            "data_type": "electricity",
            "equipment_id": equipment["id"],
            "tag_id": tag["id"],
            "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            "page": 1,
            "page_size": 10,
        },
        headers=headers,
    )
    items = assert_page(page)

    assert items
    assert len(items) <= 10
    assert all(item["equipment_id"] == equipment["id"] for item in items)
    assert all(item["tag_id"] == tag["id"] for item in items)
    assert all("log_time" in item and "tag_value" in item for item in items)


def test_dashboard_summary_returns_p0_metrics(
    client: TestClient,
    request: pytest.FixtureRequest,
) -> None:
    headers = admin_headers(client)
    _create_equipment_and_tag(client, headers, request)
    first_success(
        client,
        "POST",
        [
            "/api/ems-data/mock",
            "/api/ems-data/generate",
            "/api/ems-data/mock-data",
        ],
        json={"days": 1},
        headers=headers,
    )

    _, summary = first_success(
        client,
        "GET",
        [
            "/api/statistics/summary",
            "/api/statistics/dashboard/summary",
            "/api/statistics/dashboard",
        ],
        headers=headers,
    )

    assert set(summary) >= {
        "equipment_count",
        "total_electricity",
        "total_fee",
        "demand_peak",
        "trend",
        "ranking",
    }
    assert summary["equipment_count"] >= 1
    assert summary["total_electricity"] >= 0
    assert summary["total_fee"] >= 0
    assert summary["demand_peak"] >= 0
    assert isinstance(summary["trend"], list)
    assert isinstance(summary["ranking"], list)


def test_statistics_energy_ranking_and_demand_analysis(
    client: TestClient,
    request: pytest.FixtureRequest,
) -> None:
    headers = admin_headers(client)
    space = _create_space(client, headers, request)
    equipment, tag = _create_equipment_and_tag(client, headers, request, space_id=space["id"])
    assert_success_response(client.post("/api/ems-data/mock", json={"days": 2}, headers=headers))

    end_time = datetime.now() + timedelta(hours=1)
    start_time = end_time - timedelta(days=3)

    ranking = assert_success_response(
        client.get(
            "/api/statistics/energy-ranking",
            params={
                "space_id": space["id"],
                "equipment_id": equipment["id"],
                "tag_id": tag["id"],
                "ranking_type": "tag",
                "metric": "total",
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            },
            headers=headers,
        )
    )

    assert set(ranking) >= {"ranking", "items", "time_range", "scope", "total_value"}
    assert ranking["scope"]["space_id"] == space["id"]
    assert ranking["scope"]["equipment_id"] == equipment["id"]
    assert ranking["scope"]["tag_id"] == tag["id"]
    assert ranking["ranking"]
    assert ranking["ranking"][0]["space_id"] == space["id"]
    assert ranking["ranking"][0]["equipment_id"] == equipment["id"]
    assert ranking["ranking"][0]["tag_id"] == tag["id"]
    assert ranking["ranking"][0]["metric_value"] >= 0

    demand = assert_success_response(
        client.get(
            "/api/statistics/demand-analysis",
            params={
                "space_id": space["id"],
                "equipment_id": equipment["id"],
                "tag_id": tag["id"],
                "granularity": "day",
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            },
            headers=headers,
        )
    )

    assert set(demand) >= {"trend", "time_range", "scope", "peak_demand", "average_demand", "sample_count"}
    assert demand["scope"]["space_id"] == space["id"]
    assert demand["scope"]["equipment_id"] == equipment["id"]
    assert demand["scope"]["tag_id"] == tag["id"]
    assert demand["sample_count"] >= 1
    assert demand["peak_demand"] >= demand["average_demand"] >= 0
    assert demand["demand_range"] >= 0
    assert isinstance(demand["trend"], list)
    assert demand["trend"]


def test_monitoring_params_list_and_summary(
    client: TestClient,
    request: pytest.FixtureRequest,
) -> None:
    headers = admin_headers(client)
    space = _create_space(client, headers, request)
    equipment, tag = _create_equipment_and_tag(client, headers, request, space_id=space["id"])
    assert_success_response(client.post("/api/ems-data/mock", json={"days": 1}, headers=headers))

    end_time = datetime.now() + timedelta(hours=1)
    start_time = end_time - timedelta(days=1)

    monitoring_page = assert_success_response(
        client.get(
            "/api/ems-data/monitoring-params",
            params={
                "space_id": space["id"],
                "equipment_id": equipment["id"],
                "tag_type": "electricity",
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
                "page": 1,
                "page_size": 10,
            },
            headers=headers,
        )
    )

    items = assert_page(monitoring_page)
    assert monitoring_page["list"] == items
    assert items
    assert items[0]["space_id"] == space["id"]
    assert items[0]["equipment_id"] == equipment["id"]
    assert items[0]["latest_time"] is not None
    assert items[0]["status"] in {"online", "offline", "no_data"}
    assert items[0]["period_records"] >= 1
    assert items[0]["period_total_value"] >= 0

    summary = assert_success_response(
        client.get(
            "/api/ems-data/monitoring-params/summary",
            params={
                "space_id": space["id"],
                "equipment_id": equipment["id"],
                "tag_type": "electricity",
                "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "end_time": end_time.strftime("%Y-%m-%d %H:%M:%S"),
            },
            headers=headers,
        )
    )

    assert set(summary) >= {
        "time_range",
        "scope",
        "total_parameters",
        "active_parameters",
        "offline_parameters",
        "no_data_parameters",
        "period_records",
        "period_total_value",
        "by_tag_type",
        "trend",
    }
    assert summary["scope"]["space_id"] == space["id"]
    assert summary["scope"]["equipment_id"] == equipment["id"]
    assert summary["total_parameters"] >= 1
    assert summary["period_records"] >= 1
    assert summary["period_total_value"] >= 0
    assert isinstance(summary["by_tag_type"], list)
    assert summary["by_tag_type"]
    assert summary["by_tag_type"][0]["tag_type"] == tag["tag_type"]
    assert isinstance(summary["trend"], list)
