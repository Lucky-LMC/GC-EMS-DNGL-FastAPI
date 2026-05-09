from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from conftest import admin_headers, assert_page, assert_success_response, unique_code


def _create_equipment(client: TestClient, headers: dict[str, str], request: pytest.FixtureRequest) -> dict:
    payload = {
        "code": unique_code("EQ-TST", request),
        "name": "测试配电柜",
        "status": "running",
        "location": "测试区域",
        "remark": "pytest equipment",
    }
    data = assert_success_response(client.post("/api/equipments", json=payload, headers=headers))

    assert data["id"] > 0
    assert data["code"] == payload["code"]
    assert data["name"] == payload["name"]
    return data


def test_equipment_crud_flow(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    equipment = _create_equipment(client, headers, request)
    equipment_id = equipment["id"]

    page = assert_success_response(client.get("/api/equipments", params={"page": 1, "page_size": 20}, headers=headers))
    items = assert_page(page)
    assert any(item["id"] == equipment_id for item in items)

    updated = assert_success_response(
        client.put(
            f"/api/equipments/{equipment_id}",
            json={"name": "测试配电柜-更新", "status": "maintenance", "location": "测试区域 B"},
            headers=headers,
        )
    )
    assert updated["id"] == equipment_id
    assert updated["name"] == "测试配电柜-更新"
    assert updated["status"] == "maintenance"

    assert_success_response(client.delete(f"/api/equipments/{equipment_id}", headers=headers))

    page_after_delete = assert_success_response(
        client.get("/api/equipments", params={"page": 1, "page_size": 100}, headers=headers)
    )
    assert all(item["id"] != equipment_id for item in assert_page(page_after_delete))


def test_tag_crud_and_filter_by_equipment(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    equipment = _create_equipment(client, headers, request)
    equipment_id = equipment["id"]

    payload = {
        "code": unique_code("TAG-TST", request),
        "name": "测试电量点位",
        "tag_type": "electricity",
        "unit": "kWh",
        "equipment_id": equipment_id,
        "remark": "pytest tag",
    }
    tag = assert_success_response(client.post("/api/tags", json=payload, headers=headers))
    tag_id = tag["id"]

    assert tag["code"] == payload["code"]
    assert tag["equipment_id"] == equipment_id
    assert tag["tag_type"] == "electricity"

    filtered = assert_success_response(
        client.get("/api/tags", params={"equipment_id": equipment_id, "page": 1, "page_size": 20}, headers=headers)
    )
    assert any(item["id"] == tag_id for item in assert_page(filtered))

    updated = assert_success_response(
        client.put(
            f"/api/tags/{tag_id}",
            json={"name": "测试电量点位-更新", "unit": "MWh"},
            headers=headers,
        )
    )
    assert updated["id"] == tag_id
    assert updated["name"] == "测试电量点位-更新"
    assert updated["unit"] == "MWh"

    assert_success_response(client.delete(f"/api/tags/{tag_id}", headers=headers))

    filtered_after_delete = assert_success_response(
        client.get("/api/tags", params={"equipment_id": equipment_id, "page": 1, "page_size": 100}, headers=headers)
    )
    assert all(item["id"] != tag_id for item in assert_page(filtered_after_delete))


def test_equipment_space_binding_and_delete_guard(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    space = assert_success_response(
        client.post(
            "/api/spaces",
            json={"name": unique_code("SPACE-TPM", request)},
            headers=headers,
        )
    )

    equipment = assert_success_response(
        client.post(
            "/api/equipments",
            json={
                "code": unique_code("EQ-SPC", request),
                "name": "space-bound equipment",
                "status": "running",
                "space_id": space["id"],
            },
            headers=headers,
        )
    )
    assert equipment["space_id"] == space["id"]
    assert equipment["space_name"] == space["name"]

    page = assert_success_response(client.get("/api/equipments", params={"page": 1, "page_size": 100}, headers=headers))
    items = assert_page(page)
    matched = next(item for item in items if item["id"] == equipment["id"])
    assert matched["space_name"] == space["name"]

    assert_success_response(
        client.post(
            "/api/tags",
            json={
                "code": unique_code("TAG-SPC", request),
                "name": "delete-guard tag",
                "tag_type": "electricity",
                "unit": "kWh",
                "equipment_id": equipment["id"],
            },
            headers=headers,
        )
    )

    response = client.delete(f"/api/equipments/{equipment['id']}", headers=headers)
    assert response.status_code == 400
