# Test Plan Reference

## P0 Acceptance

- App starts with `uv run uvicorn app.main:app --reload`.
- `/docs` is reachable.
- SQLite database initializes.
- Admin user can log in.
- Protected API rejects unauthenticated requests.
- Equipment categories, equipment, and tags support CRUD.
- Mock EMS data can be generated deterministically.
- Dashboard returns total electricity, total fee, demand peak, equipment count, trend, and ranking data.

## Required API Test Groups

- Auth: login success, login failure, current user, protected route.
- TPM: equipment tree CRUD, equipment CRUD, tag CRUD, tag list by equipment.
- EMS data: mock generation, time-range query, pagination, CSV export.
- Statistics: dashboard overview, trend, ranking, equipment detail.
- Fee: energy rate master/detail CRUD and active-rate lookup.

## Database Compatibility

- SQLite must pass default test suite.
- MySQL 8.0+ must be checked for schema-specific changes, date/time aggregation, indexes, and SQL expressions.

## UI Smoke Checks

- Login page shows errors.
- Dashboard loads and shows empty-state or data-state.
- Table pages paginate and reset filters.
- Mutation actions show success/failure messages.
