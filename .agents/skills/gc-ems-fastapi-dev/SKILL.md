---
name: gc-ems-fastapi-dev
description: Build, modify, or review the GC-EMS-DNGL-FastAPI project. Use when working on this Python/FastAPI EMS data display and CRUD management system for OpenClaw integration, including project scaffolding, uv setup, FastAPI routers, services, SQLAlchemy integration, static management pages, tests, and implementation tasks derived from 需求文档.md or 开发文档.md.
---

# GC EMS FastAPI Development

## Required Context

Before implementing project code, read:

- `需求文档.md` for product scope, functional requirements, data requirements, and acceptance criteria.
- `开发文档.md` for architecture, directory structure, coding conventions, API format, database strategy, and phased delivery.
- `references/project-map.md` for the condensed module map.

## Workflow

1. Match the task to P0/P1/P2/P3 from `开发文档.md`.
2. Preserve the documented architecture: FastAPI + SQLAlchemy + Pydantic + uv.
3. Prefer SQLite-compatible implementations first, while keeping MySQL 8.0+ compatibility.
4. Treat P0 as an OpenClaw-oriented data display and CRUD management system; do not expand into full industrial EMS workflows unless requested.
5. Keep modules separated by domain: `auth`, `base`, `tpm`, `ems`, `cmms`.
6. Use the unified API response shape:

```json
{"code": 0, "message": "success", "data": {}}
```

7. Keep frontend simple unless requested otherwise: static HTML/CSS/JavaScript served by FastAPI.
8. Add or update tests for changed API behavior.
9. Verify with `uv run pytest` when tests exist and `uv run uvicorn app.main:app --reload` when startup behavior changes.

## Defaults

- Use `app.main:app` as the FastAPI entrypoint.
- Use `DATABASE_URL=sqlite:///./data/dev.db` for local development.
- Use JWT for authentication.
- Use lowercase snake_case for database fields and file names.
- Do not reuse the incomplete Java/Vue source as runtime code; use it only as business reference when needed.
