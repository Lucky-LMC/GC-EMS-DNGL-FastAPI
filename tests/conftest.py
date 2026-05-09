from __future__ import annotations

import importlib
import sys
from collections.abc import Iterable
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient


def _reload_app_modules() -> None:
    for module_name in list(sys.modules):
        if module_name == "app" or module_name.startswith("app."):
            del sys.modules[module_name]


@pytest.fixture()
def client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Iterable[TestClient]:
    db_file = tmp_path / "gc_ems_test.db"
    monkeypatch.setenv("APP_ENV", "test")
    monkeypatch.setenv("SECRET_KEY", "test-secret-key")
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_file.as_posix()}")
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")

    _reload_app_modules()
    main = importlib.import_module("app.main")
    with TestClient(main.app) as test_client:
        yield test_client
    _reload_app_modules()


def assert_success_response(response, *, status_code: int = 200) -> Any:
    assert response.status_code == status_code, response.text
    payload = response.json()
    assert payload["code"] == 0
    assert payload["message"] == "success"
    assert "data" in payload
    return payload["data"]


def assert_page(data: dict[str, Any]) -> list[dict[str, Any]]:
    assert set(data) >= {"items", "total", "page", "page_size"}
    assert isinstance(data["items"], list)
    assert data["total"] >= len(data["items"])
    assert data["page"] >= 1
    assert data["page_size"] >= 1
    return data["items"]


def admin_headers(client: TestClient) -> dict[str, str]:
    data = assert_success_response(
        client.post(
            "/api/auth/login",
            json={"username": "admin", "password": "admin123"},
        )
    )
    token = data["access_token"]
    assert data.get("token_type", "bearer").lower() == "bearer"
    return {"Authorization": f"Bearer {token}"}


def unique_code(prefix: str, request: pytest.FixtureRequest) -> str:
    safe_name = request.node.name.replace("[", "_").replace("]", "_").replace("-", "_")
    return f"{prefix}-{safe_name}"[:60]


def first_success(client: TestClient, method: str, paths: list[str], **kwargs: Any) -> tuple[str, Any]:
    responses = []
    for path in paths:
        response = client.request(method, path, **kwargs)
        responses.append(f"{method} {path} -> {response.status_code}: {response.text[:200]}")
        if response.status_code == 200:
            return path, assert_success_response(response)
    pytest.fail("No candidate endpoint returned a unified success response:\n" + "\n".join(responses))

