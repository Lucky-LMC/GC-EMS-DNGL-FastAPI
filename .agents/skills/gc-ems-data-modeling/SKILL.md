---
name: gc-ems-data-modeling
description: Design or modify database models, SQLAlchemy ORM entities, seed data, mock data, migrations, query indexes, and energy statistics for GC-EMS-DNGL-FastAPI. Use for MySQL 8.0+, SQLite compatibility, EMS time-series tables, equipment/tag schemas, fee-rate schemas, and dashboard/statistics queries.
---

# GC EMS Data Modeling

## Required Context

Before database or statistics work, read:

- `需求文档.md` sections 8-9 for data and API requirements.
- `开发文档.md` sections 6, 8, 10, and 11 for database, module, mock data, and testing rules.
- `references/data-model.md` for the condensed schema and indexing guidance.

## Modeling Rules

1. Keep all ORM models compatible with SQLite and MySQL 8.0+.
2. Use lowercase snake_case table and column names.
3. Prefer explicit relationships for equipment, tags, energy rates, and time-series data.
4. Put time-series fields on every EMS data table: `tag_id`, `equipment_id`, `log_time`, `tag_value`, `year`, `month`, `day`, `time`, `year_month`, `week`, `day_of_week`.
5. Add indexes for `equipment_id`, `tag_id`, `log_time`, `(equipment_id, log_time)`, and `(tag_id, log_time)` on EMS time-series tables.
6. Keep seed data deterministic so tests and demos are reproducible.
7. Keep statistics queries paginated or range-limited; do not design dashboard APIs around unbounded scans.

## Priority Schema

P0 tables:

- `sys_user`, `sys_role`, `sys_user_role`
- `base_space`, `base_energy_type`
- `tpm_equipment_tree`, `tpm_equipment`, `tpm_tag`
- `ems_data_current`, `ems_data_voltage`, `ems_data_power`, `ems_data_demand`, `ems_data_electricity`
- `base_energy_rate`, `base_energy_rate_detail`

P1/P2 tables:

- `base_elecfee_base`, `base_elecfee_degree`, `base_elecfee_ratio`
- `cmms_inspect_plan`, `cmms_inspect`, `cmms_inspect_feedback`, `cmms_spotcheck_item`, `cmms_submission`

## Verification

- Run schema initialization against SQLite.
- If MySQL changes are involved, document the MySQL 8.0+ compatibility point.
- Test representative queries for time-range filters, equipment filters, pagination, and statistics aggregation.
