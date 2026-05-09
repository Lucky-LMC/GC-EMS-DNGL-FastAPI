from __future__ import annotations

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from conftest import admin_headers, assert_page, assert_success_response, unique_code


def _create_space(client: TestClient, headers: dict[str, str], request: pytest.FixtureRequest, prefix: str) -> dict:
    return assert_success_response(
        client.post(
            "/api/spaces",
            json={"name": unique_code(prefix, request)},
            headers=headers,
        )
    )


def _create_equipment(
    client: TestClient,
    headers: dict[str, str],
    request: pytest.FixtureRequest,
    *,
    space_id: int | None = None,
) -> dict:
    payload = {
        "code": unique_code("EQ-CMMS", request),
        "name": f"repair-equipment-{request.node.name}"[:100],
        "status": "running",
        "space_id": space_id,
    }
    return assert_success_response(client.post("/api/equipments", json=payload, headers=headers))


def test_repair_order_crud_flow(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    space = _create_space(client, headers, request, "SPACE-CMMS")
    equipment = _create_equipment(client, headers, request, space_id=space["id"])

    created = assert_success_response(
        client.post(
            "/api/cmms/repair-orders",
            json={
                "order_no": unique_code("WO", request),
                "title": "bearing overheat alarm",
                "description": "temperature rose above threshold",
                "equipment_id": equipment["id"],
                "priority": "high",
                "reported_by": "dispatcher",
            },
            headers=headers,
        )
    )
    repair_order_id = created["id"]

    assert created["equipment_id"] == equipment["id"]
    assert created["equipment_name"] == equipment["name"]
    assert created["space_id"] == space["id"]
    assert created["space_name"] == space["name"]
    assert created["status"] == "pending"
    assert created["reported_at"] is not None

    page = assert_success_response(
        client.get(
            "/api/cmms/repair-orders",
            params={"keyword": created["order_no"], "status": "pending", "page": 1, "page_size": 20},
            headers=headers,
        )
    )
    items = assert_page(page)
    assert any(item["id"] == repair_order_id for item in items)

    detail = assert_success_response(client.get(f"/api/cmms/repair-orders/{repair_order_id}", headers=headers))
    assert detail["id"] == repair_order_id
    assert detail["order_no"] == created["order_no"]

    updated = assert_success_response(
        client.put(
            f"/api/cmms/repair-orders/{repair_order_id}",
            json={
                "status": "completed",
                "assignee_name": "maintainer-a",
                "planned_start_at": "2026-04-25T09:30:00",
            },
            headers=headers,
        )
    )
    assert updated["status"] == "completed"
    assert updated["assignee_name"] == "maintainer-a"
    assert updated["planned_start_at"] == "2026-04-25T09:30:00"
    assert updated["completed_at"] is not None
    datetime.fromisoformat(updated["completed_at"])

    assert_success_response(client.delete(f"/api/cmms/repair-orders/{repair_order_id}", headers=headers))

    page_after_delete = assert_success_response(
        client.get("/api/cmms/repair-orders", params={"page": 1, "page_size": 50}, headers=headers)
    )
    assert all(item["id"] != repair_order_id for item in assert_page(page_after_delete))


def test_repair_order_rejects_mismatched_space(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    equipment_space = _create_space(client, headers, request, "SPACE-MATCH")
    other_space = _create_space(client, headers, request, "SPACE-OTHER")
    equipment = _create_equipment(client, headers, request, space_id=equipment_space["id"])

    response = client.post(
        "/api/cmms/repair-orders",
        json={
            "order_no": unique_code("WO-BAD", request),
            "title": "space mismatch",
            "equipment_id": equipment["id"],
            "space_id": other_space["id"],
        },
        headers=headers,
    )

    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == 400
    assert payload["message"] == "Space does not match equipment"

