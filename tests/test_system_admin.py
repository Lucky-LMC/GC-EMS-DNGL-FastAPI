from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from conftest import admin_headers, assert_page, assert_success_response, unique_code


def _username(request: pytest.FixtureRequest, suffix: str = "") -> str:
    return f"{unique_code('user', request).replace('-', '').replace('_', '')[:24]}{suffix}"[:32].lower()


def _role_code(request: pytest.FixtureRequest, suffix: str = "") -> str:
    return f"{unique_code('ROLE', request).replace('-', '').replace('_', '')[:24]}{suffix}"[:32].upper()


def test_system_user_role_binding_flow(client: TestClient, request: pytest.FixtureRequest) -> None:
    headers = admin_headers(client)
    username = _username(request)
    role_code = _role_code(request)
    role_name = f"role-{request.node.name}"[:60]

    created_role = assert_success_response(
        client.post(
            "/api/system/roles",
            json={"code": role_code, "name": role_name, "remark": "pytest role"},
            headers=headers,
        )
    )
    role_id = created_role["id"]
    assert created_role["code"] == role_code
    assert created_role["user_count"] == 0

    created_user = assert_success_response(
        client.post(
            "/api/system/users",
            json={
                "username": username,
                "password": "initial-pass",
                "real_name": "pytest user",
                "remark": "pytest user",
            },
            headers=headers,
        )
    )
    user_id = created_user["id"]
    assert created_user["username"] == username
    assert created_user["role_ids"] == []
    assert created_user["role_names"] == []

    users_page = assert_success_response(
        client.get("/api/system/users", params={"keyword": username, "page": 1, "page_size": 20}, headers=headers)
    )
    assert any(item["id"] == user_id for item in assert_page(users_page))

    updated_user = assert_success_response(
        client.put(
            f"/api/system/users/{user_id}",
            json={"real_name": "pytest user updated", "password": "updated-pass"},
            headers=headers,
        )
    )
    assert updated_user["real_name"] == "pytest user updated"

    bound_user = assert_success_response(
        client.put(
            f"/api/system/users/{user_id}/roles",
            json={"role_ids": [role_id]},
            headers=headers,
        )
    )
    assert bound_user["role_ids"] == [role_id]
    assert bound_user["role_names"] == [role_name]

    user_roles = assert_success_response(client.get(f"/api/system/users/{user_id}/roles", headers=headers))
    assert user_roles["user_id"] == user_id
    assert len(user_roles["roles"]) == 1
    assert user_roles["roles"][0]["id"] == role_id

    roles_page = assert_success_response(
        client.get("/api/system/roles", params={"keyword": role_code, "page": 1, "page_size": 20}, headers=headers)
    )
    matching_roles = [item for item in assert_page(roles_page) if item["id"] == role_id]
    assert matching_roles
    assert matching_roles[0]["user_count"] == 1

    login_data = assert_success_response(
        client.post("/api/auth/login", json={"username": username, "password": "updated-pass"})
    )
    user_headers = {"Authorization": f"Bearer {login_data['access_token']}"}
    current_user = assert_success_response(client.get("/api/auth/me", headers=user_headers))
    assert current_user["username"] == username

    delete_role_while_bound = client.delete(f"/api/system/roles/{role_id}", headers=headers)
    assert delete_role_while_bound.status_code == 400
    assert delete_role_while_bound.json()["code"] == 400

    unbound_user = assert_success_response(
        client.put(
            f"/api/system/users/{user_id}/roles",
            json={"role_ids": []},
            headers=headers,
        )
    )
    assert unbound_user["role_ids"] == []
    assert unbound_user["role_names"] == []

    assert_success_response(client.delete(f"/api/system/users/{user_id}", headers=headers))
    assert_success_response(client.delete(f"/api/system/roles/{role_id}", headers=headers))

    users_page_after_delete = assert_success_response(
        client.get("/api/system/users", params={"keyword": username, "page": 1, "page_size": 20}, headers=headers)
    )
    assert all(item["id"] != user_id for item in assert_page(users_page_after_delete))

    roles_page_after_delete = assert_success_response(
        client.get("/api/system/roles", params={"keyword": role_code, "page": 1, "page_size": 20}, headers=headers)
    )
    assert all(item["id"] != role_id for item in assert_page(roles_page_after_delete))


def test_delete_current_user_is_rejected(client: TestClient) -> None:
    headers = admin_headers(client)
    current_user = assert_success_response(client.get("/api/auth/me", headers=headers))

    response = client.delete(f"/api/system/users/{current_user['id']}", headers=headers)

    assert response.status_code == 400
    payload = response.json()
    assert payload["code"] == 400
    assert payload["message"]

