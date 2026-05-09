---
name: gc-ems-ops
description: Configure and operate GC-EMS-DNGL-FastAPI runtime environments. Use for uv dependency setup, pyproject configuration, .env files, SQLite/MySQL 8.0+ switching, Uvicorn startup, Nginx reverse proxy notes, deployment documentation, smoke checks, and local troubleshooting.
---

# GC EMS Ops

## Required Context

Before ops or runtime work, read:

- `开发文档.md` sections 3, 6, 12, and 14 for environment, database, phases, and deliverables.
- `references/runtime.md` for runtime defaults and environment variables.

## Runtime Rules

1. Use `uv` for environment and commands.
2. Keep SQLite as the default local development database.
3. Keep MySQL 8.0+ as the production/integration target.
4. Do not commit secrets; provide `.env.example` instead.
5. Default app import path is `app.main:app`.
6. Default local command is:

```powershell
uv run uvicorn app.main:app --reload
```

7. Add startup and migration instructions whenever runtime behavior changes.
8. For deployment notes, prefer Uvicorn behind Nginx.

## Smoke Verification

- Check dependency install with `uv sync`.
- Check service startup.
- Check `/docs`.
- Check database initialization.
- Check login and dashboard load after seed data.

