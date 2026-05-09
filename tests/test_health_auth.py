from __future__ import annotations

from fastapi.testclient import TestClient

from conftest import admin_headers, assert_success_response


def test_health_check_returns_unified_success(client: TestClient) -> None:
    data = assert_success_response(client.get("/api/health"))

    assert isinstance(data, dict)
    assert data.get("status") in {"ok", "healthy", "up"}


def test_admin_can_login_and_read_current_user(client: TestClient) -> None:
    headers = admin_headers(client)

    current_user = assert_success_response(client.get("/api/auth/me", headers=headers))

    assert current_user["username"] == "admin"
    assert current_user["is_active"] is True
    assert "password" not in current_user
    assert "password_hash" not in current_user


def test_login_rejects_invalid_password(client: TestClient) -> None:
    response = client.post(
        "/api/auth/login",
        json={"username": "admin", "password": "wrong-password"},
    )

    assert response.status_code in {400, 401, 422}
    payload = response.json()
    if isinstance(payload, dict) and "code" in payload:
        assert payload["code"] != 0

