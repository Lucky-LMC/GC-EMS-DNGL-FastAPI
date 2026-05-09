from __future__ import annotations

from fastapi.testclient import TestClient

from conftest import admin_headers, assert_success_response


def test_extended_module_summaries(client: TestClient) -> None:
    headers = admin_headers(client)

    device_health = assert_success_response(client.get("/api/device-health/summary", headers=headers))
    assert set(device_health) >= {"equipment_count", "healthy_count", "warning_count", "items"}

    messages = assert_success_response(client.get("/api/messages/alerts", headers=headers))
    assert set(messages) >= {"total", "high_count", "medium_count", "items"}

    monitor = assert_success_response(client.get("/api/system-monitor/summary", headers=headers))
    assert set(monitor) >= {"environment", "equipment_count", "tag_count", "data_count", "docs_enabled"}

    carbon = assert_success_response(client.get("/api/carbon/summary", headers=headers))
    assert set(carbon) >= {"total_electricity", "estimated_carbon_emission", "emission_factor", "unit"}

    pv = assert_success_response(client.get("/api/photovoltaic/summary", headers=headers))
    assert set(pv) >= {"station_count", "equipment_count", "total_generation", "unit", "items"}
