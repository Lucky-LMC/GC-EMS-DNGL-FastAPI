from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from conftest import admin_headers, assert_page, assert_success_response, unique_code


def _energy_type_code(request: pytest.FixtureRequest, suffix: str = "") -> str:
    code = unique_code("ET", request).replace("_", "")[:20]
    return f"{code}{suffix}"[:32]


def _create_space(
    client: TestClient,
    headers: dict[str, str],
    *,
    name: str,
    parent_id: int | None = None,
    remark: str | None = None,
) -> dict:
    payload = {"name": name, "parent_id": parent_id, "remark": remark}
    return assert_success_response(client.post("/api/spaces", json=payload, headers=headers))


def _create_energy_type(
    client: TestClient,
    headers: dict[str, str],
    *,
    code: str,
    name: str,
    unit: str = "kWh",
    remark: str | None = None,
) -> dict:
    payload = {"code": code, "name": name, "unit": unit, "remark": remark}
    return assert_success_response(client.post("/api/energy-types", json=payload, headers=headers))


def test_space_crud_flow(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    space_name = f"space-{request.node.name}"[:80]

    created = _create_space(client, headers, name=space_name, remark="pytest space")
    space_id = created["id"]

    assert created["name"] == space_name
    assert created["parent_id"] is None
    assert created["parent_name"] is None
    assert created["equipment_count"] == 0

    page = assert_success_response(
        client.get("/api/spaces", params={"keyword": space_name, "page": 1, "page_size": 20}, headers=headers)
    )
    items = assert_page(page)
    assert any(item["id"] == space_id for item in items)

    updated_name = f"{space_name}-updated"[:100]
    updated = assert_success_response(
        client.put(
            f"/api/spaces/{space_id}",
            json={"name": updated_name, "remark": "updated"},
            headers=headers,
        )
    )
    assert updated["id"] == space_id
    assert updated["name"] == updated_name
    assert updated["remark"] == "updated"

    assert_success_response(client.delete(f"/api/spaces/{space_id}", headers=headers))

    page_after_delete = assert_success_response(
        client.get("/api/spaces", params={"keyword": updated_name, "page": 1, "page_size": 20}, headers=headers)
    )
    assert all(item["id"] != space_id for item in assert_page(page_after_delete))


def test_delete_space_rejects_when_child_exists(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    parent = _create_space(client, headers, name=f"parent-{request.node.name}"[:80], remark="parent")
    _create_space(
        client,
        headers,
        name=f"child-{request.node.name}"[:80],
        parent_id=parent["id"],
        remark="child",
    )

    response = client.delete(f"/api/spaces/{parent['id']}", headers=headers)

    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == 400
    assert payload["message"]


def test_energy_type_crud_flow(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    code = _energy_type_code(request)
    name = f"energy-type-{request.node.name}"[:60]

    created = _create_energy_type(client, headers, code=code, name=name, unit="kWh", remark="pytest type")
    energy_type_id = created["id"]

    assert created["code"] == code
    assert created["name"] == name
    assert created["unit"] == "kWh"
    assert created["rate_count"] == 0

    page = assert_success_response(
        client.get("/api/energy-types", params={"keyword": code, "page": 1, "page_size": 20}, headers=headers)
    )
    items = assert_page(page)
    assert any(item["id"] == energy_type_id for item in items)

    updated_code = _energy_type_code(request, "U")
    updated = assert_success_response(
        client.put(
            f"/api/energy-types/{energy_type_id}",
            json={"code": updated_code, "name": f"{name}-updated", "unit": "MWh"},
            headers=headers,
        )
    )
    assert updated["id"] == energy_type_id
    assert updated["code"] == updated_code
    assert updated["name"] == f"{name}-updated"
    assert updated["unit"] == "MWh"

    assert_success_response(client.delete(f"/api/energy-types/{energy_type_id}", headers=headers))

    page_after_delete = assert_success_response(
        client.get("/api/energy-types", params={"keyword": updated_code, "page": 1, "page_size": 20}, headers=headers)
    )
    assert all(item["id"] != energy_type_id for item in assert_page(page_after_delete))


def test_delete_energy_type_rejects_when_rate_exists(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    energy_type = _create_energy_type(
        client,
        headers,
        code=_energy_type_code(request),
        name=f"protected-{request.node.name}"[:60],
        unit="Nm3",
        remark="linked rate",
    )
    assert_success_response(
        client.post(
            "/api/energy-rates",
            json={
                "name": f"rate-{request.node.name}"[:80],
                "energy_type_code": energy_type["code"],
                "unit": energy_type["unit"],
                "details": [{"period_type": "flat", "start_time": "00:00", "end_time": "23:59", "price": 0.52}],
            },
            headers=headers,
        )
    )

    response = client.delete(f"/api/energy-types/{energy_type['id']}", headers=headers)

    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == 400
    assert payload["message"]
