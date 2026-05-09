# GC-EMS 数据库查询参考

当用户要做临时 SQL 分析、跨表核对、接口未覆盖的统计任务时，使用本文件。

## 1. 连接方式

当前查询账号固定为：

- Host：`127.0.0.1`
- Port：`3306`
- Database：`gc_ems_dngl`
- Username：`openclaw_read`
- Password：`openclaw_read`

示例：

```powershell
# 使用Docker连接MySQL
docker exec mysql-container mysql -h 127.0.0.1 -P 3306 -uopenclaw_read -popenclaw_read gc_ems_dngl -e "SELECT 1;"

# 或者直接进入Docker容器执行
# docker exec -it mysql-container mysql -uopenclaw_read -popenclaw_read gc_ems_dngl
```

查询任务统一使用 `openclaw_read`。

## 2. 安全规则

- 禁止用 SQL 新增、修改、删除业务数据。
- 查询、统计、分析任务必须走数据库，只允许只读操作。
- 查询逻辑删除表时，默认带 `WHERE is_deleted = 0`。
- 开放式列表查询尽量加 `LIMIT`。

## 3. 核心表

### 系统

- `sys_user`
  - `id`, `username`, `password_hash`, `real_name`, `is_active`, `is_deleted`
- `sys_role`
  - `id`, `code`, `name`, `is_active`, `is_deleted`
- `sys_user_role`
  - `id`, `user_id`, `role_id`

### 基础资料

- `base_space`
  - `id`, `name`, `parent_id`, `remark`, `is_deleted`
- `base_energy_type`
  - `id`, `code`, `name`, `unit`, `is_deleted`
- `base_energy_rate`
  - `id`, `name`, `energy_type_code`, `unit`, `valid_from`, `valid_to`, `is_deleted`
- `base_energy_rate_detail`
  - `id`, `rate_id`, `period_type`, `start_time`, `end_time`, `price`, `is_deleted`

### TPM

- `tpm_equipment_tree`
  - `id`, `name`, `parent_id`, `is_deleted`
- `tpm_equipment`
  - `id`, `code`, `name`, `equipment_tree_id`, `space_id`, `status`, `location`, `is_deleted`
- `tpm_tag`
  - `id`, `code`, `name`, `tag_type`, `unit`, `equipment_id`, `is_deleted`

### CMMS

- `cmms_repair_order`
  - `id`, `order_no`, `title`, `equipment_id`, `space_id`, `priority`, `status`, `reported_by`, `assignee_name`, `reported_at`, `completed_at`, `is_deleted`

### EMS

- `ems_data_electricity`
  - `id`, `tag_id`, `tag_name`, `equipment_id`, `equipment_name`, `log_time`, `tag_value`, `day`, `year_month`, `week`

## 4. 典型关联路径

- 设备所属区域：
  - `tpm_equipment.space_id -> base_space.id`
- 点位所属设备：
  - `tpm_tag.equipment_id -> tpm_equipment.id`
- 工单所属设备：
  - `cmms_repair_order.equipment_id -> tpm_equipment.id`
- 工单所属区域：
  - `cmms_repair_order.space_id -> base_space.id`
- 电量数据所属设备：
  - `ems_data_electricity.equipment_id -> tpm_equipment.id`

## 5. 常用 SQL 模板

### 5.1 设备状态分布

```sql
SELECT status, COUNT(*) AS total
FROM tpm_equipment
WHERE is_deleted = 0
GROUP BY status
ORDER BY total DESC;
```

### 5.2 设备能耗 Top 10

```sql
SELECT equipment_id, equipment_name, SUM(tag_value) AS total_kwh
FROM ems_data_electricity
GROUP BY equipment_id, equipment_name
ORDER BY total_kwh DESC
LIMIT 10;
```

### 5.3 未完成维修工单

```sql
SELECT order_no, title, priority, status, reported_at
FROM cmms_repair_order
WHERE is_deleted = 0
  AND status IN ('pending', 'in_progress')
ORDER BY reported_at DESC
LIMIT 20;
```

### 5.4 本月按设备统计日电量

```sql
SELECT day, equipment_name, SUM(tag_value) AS total_kwh
FROM ems_data_electricity
WHERE day >= DATE_FORMAT(CURDATE(), '%Y-%m-01')
GROUP BY day, equipment_name
ORDER BY day DESC, total_kwh DESC
LIMIT 100;
```

### 5.5 查询某设备下的点位

```sql
SELECT t.id, t.code, t.name, t.tag_type, t.unit
FROM tpm_tag t
JOIN tpm_equipment e ON e.id = t.equipment_id
WHERE t.is_deleted = 0
  AND e.is_deleted = 0
  AND e.code = 'EQ-001'
ORDER BY t.id DESC
LIMIT 50;
```
