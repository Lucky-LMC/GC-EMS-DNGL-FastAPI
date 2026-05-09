# UI Map

## P0 Pages

- Login: username, password, submit, error state.
- Dashboard: total electricity, total fee, demand peak, equipment count, trend chart, ranking table, equipment status.
- Equipment archive: search, paginated table, create/edit/delete.
- Equipment tags: filter by equipment, paginated table, create/edit/delete.
- Monitoring parameters: point type selector, equipment selector, date range, curve/table.

## P1 Pages

- Energy ranking: date range, group by equipment or space, TopN table/chart.
- Demand analysis: trend, max demand, target demand.
- Fee-rate management: master-detail rate editor.
- Data export: filtered CSV export.

## P2 Pages

- Inspection plan: CRUD and task preview.
- Inspection order: list, status update, feedback.
- Spotcheck item: CRUD.
- Submission order: CRUD and status tracking.

## Layout Rules

- Use a persistent top or side navigation.
- Keep operational tables dense and scannable.
- Use clear filters above tables.
- Use charts only where they directly support analysis.
- Always show loading and error states for API-backed views.
