# Data Model Reference

## Core Tables

- `sys_user`: login account, hashed password, status, timestamps.
- `sys_role`: role name, code, status.
- `sys_user_role`: user-role relation.
- `base_space`: area or space hierarchy.
- `base_energy_type`: energy categories.
- `base_energy_rate`: rate header with energy type, rate type, unit, valid date range.
- `base_energy_rate_detail`: time range, peak/flat/valley type, price, amount range.
- `tpm_equipment_tree`: equipment category tree.
- `tpm_equipment`: equipment archive with code, name, type, space, status.
- `tpm_tag`: collection point with tag type, unit, equipment relation.
- `ems_data_current`, `ems_data_voltage`, `ems_data_power`, `ems_data_demand`, `ems_data_electricity`: time-series EMS data.

## Time-Series Fields

Use the same time bucketing fields on each EMS data table:

- `tag_id`
- `tag_name`
- `equipment_id`
- `equipment_name`
- `log_time`
- `tag_value`
- `year`
- `month`
- `day`
- `time`
- `year_month`
- `week`
- `day_of_week`

## Point Types

- `current`: A
- `voltage`: V
- `power`: kW
- `demand`: kW
- `electricity`: kWh

## Query Patterns

- Dashboard: aggregate by current day, current month, current year.
- Ranking: group by equipment and sum electricity.
- Demand: max and trend over time.
- Equipment detail: query time-series by equipment, point type, and day/range.
- Fee estimate: join electricity totals with active energy rate details.
