from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def load_env_file() -> None:
    env_path = PROJECT_ROOT / ".env"
    if not env_path.exists():
        env_path = PROJECT_ROOT / ".env.example"
    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def ensure_sqlite_parent(database_url: str) -> None:
    if not database_url.startswith("sqlite:///"):
        return
    raw_path = database_url.removeprefix("sqlite:///")
    if not raw_path or raw_path == ":memory:":
        return
    db_path = Path(raw_path)
    if not db_path.is_absolute():
        db_path = PROJECT_ROOT / db_path
    db_path.parent.mkdir(parents=True, exist_ok=True)


def redact_database_url(database_url: str) -> str:
    parsed = urlsplit(database_url)
    if not parsed.password:
        return database_url
    username = parsed.username or ""
    hostname = parsed.hostname or ""
    port = f":{parsed.port}" if parsed.port else ""
    netloc = f"{username}:***@{hostname}{port}"
    return urlunsplit((parsed.scheme, netloc, parsed.path, parsed.query, parsed.fragment))


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Initialize the local GC-EMS-DNGL-FastAPI database.")
    parser.add_argument(
        "--with-demo-data",
        action="store_true",
        help="Generate demo electricity data after base seed data is created.",
    )
    parser.add_argument("--days", type=int, default=14, help="Demo electricity data range in days.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    os.chdir(PROJECT_ROOT)
    sys.path.insert(0, str(PROJECT_ROOT))
    load_env_file()

    database_url = os.getenv("DATABASE_URL", "sqlite:///./data/dev.db")
    ensure_sqlite_parent(database_url)

    from app.db.init_db import create_db_and_tables, ensure_demo_electricity_data, init_seed_data
    from app.db.session import SessionLocal

    create_db_and_tables()
    with SessionLocal() as db:
        init_seed_data(db)
        demo_rows = ensure_demo_electricity_data(db, days=args.days) if args.with_demo_data else 0

    print(f"Database initialized: {redact_database_url(database_url)}")
    if args.with_demo_data:
        print(f"Demo electricity rows inserted: {demo_rows}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
