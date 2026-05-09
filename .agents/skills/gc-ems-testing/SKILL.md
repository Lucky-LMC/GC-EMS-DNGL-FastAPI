---
name: gc-ems-testing
description: Test and verify GC-EMS-DNGL-FastAPI. Use for pytest suites, FastAPI TestClient/httpx API tests, SQLite/MySQL compatibility checks, seed/mock data verification, UI smoke tests, acceptance checklists, regression testing, and debugging test failures.
---

# GC EMS Testing

## Required Context

Before test work, read:

- `需求文档.md` sections 7, 10, and 13 for requirement IDs, pages, and acceptance criteria.
- `开发文档.md` sections 11-13 for test commands, required scenarios, and delivery phases.
- `references/test-plan.md` for the project testing checklist.

## Testing Rules

1. Use `pytest` as the default test runner.
2. Use FastAPI `TestClient` or `httpx` for API tests.
3. Prefer SQLite for routine tests; add MySQL 8.0+ checks only when schema, SQL, or compatibility is affected.
4. Test the unified API response shape:

```json
{"code": 0, "message": "success", "data": {}}
```

5. Cover P0 paths first: auth, equipment, tags, mock EMS data, dashboard/statistics.
6. For database changes, test initialization and representative CRUD/query paths.
7. For UI changes, verify the page loads, API errors are visible, pagination works, and key workflows can be completed.
8. When a test fails, preserve the failing behavior until the cause is understood; do not weaken assertions to pass.

## Verification Commands

Use these commands when project files exist:

```powershell
uv run pytest
uv run uvicorn app.main:app --reload
```

For focused tests:

```powershell
uv run pytest tests/test_auth.py
uv run pytest tests/test_equipment.py
uv run pytest tests/test_statistics.py
```

