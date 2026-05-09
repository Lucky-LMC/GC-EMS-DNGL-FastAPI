from __future__ import annotations

import os
import secrets
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(PROJECT_ROOT / ".env", override=False)


def _load_secret_key(app_env: str) -> str:
    configured = os.getenv("SECRET_KEY", "").strip()
    if configured:
        return configured
    if app_env == "test":
        return "test-secret-key"
    if app_env == "dev":
        return secrets.token_urlsafe(32)
    raise RuntimeError("SECRET_KEY is required outside the dev/test environment.")


def _load_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ALLOW_ORIGINS", "http://127.0.0.1:8000,http://localhost:8000")
    return [item.strip() for item in raw.split(",") if item.strip()]


@dataclass(frozen=True)
class Settings:
    app_name: str = os.getenv("APP_NAME", "电能管理系统")
    app_env: str = os.getenv("APP_ENV", "dev")
    secret_key: str = _load_secret_key(app_env)
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./data/dev.db")
    access_token_expire_minutes: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "1440"))
    cors_allow_origins: list[str] = field(default_factory=_load_cors_origins)
    docs_enabled: bool = app_env in {"dev", "test"}


settings = Settings()
