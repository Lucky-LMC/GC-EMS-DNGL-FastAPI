# GC-EMS 写操作接口参考

该技能面向当前 FastAPI 系统：

- 基础地址：`http://127.0.0.1:8000/api`
- 统一响应：`{"code": 0, "message": "success", "data": ...}`
- 鉴权方式：先通过 `/auth/login` 获取 token，再带 `Authorization: Bearer <TOKEN>`

> 规则：本文件只用于新增、修改、删除操作。
> 查询、统计、分析任务不要走 GET API，统一转到数据库只读查询。

## 1. 登录

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/auth/login" `
  -H "Content-Type: application/json" `
  -d "{\"username\":\"admin\",\"password\":\"admin123\"}"
```

## 2. 基础资料 CRUD

### 2.1 区域

- `POST /spaces`
- `PUT /spaces/{space_id}`
- `DELETE /spaces/{space_id}`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/spaces" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"name\":\"东区配电间\",\"parent_id\":null,\"remark\":\"OpenClaw 创建\"}"
```

### 2.2 能源分类

- `POST /energy-types`
- `PUT /energy-types/{id}`
- `DELETE /energy-types/{id}`

核心字段：

- `code`
- `name`
- `unit`

### 2.3 能源费率

- `POST /energy-rates`
- `PUT /energy-rates/{rate_id}`
- `DELETE /energy-rates/{rate_id}`
- `POST /energy-rates/{rate_id}/details`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/energy-rates" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"name\":\"办公电价\",\"energy_type_code\":\"electricity\",\"unit\":\"kWh\",\"details\":[{\"period_type\":\"flat\",\"start_time\":\"00:00\",\"end_time\":\"23:59\",\"price\":0.68}]}"
```

## 3. TPM 资产接口

### 3.1 设备分类

- `POST /equipment-trees`
- `PUT /equipment-trees/{tree_id}`
- `DELETE /equipment-trees/{tree_id}`

### 3.2 设备档案

- `POST /equipments`
- `PUT /equipments/{id}`
- `DELETE /equipments/{id}`

核心字段：

- `code`
- `name`
- `equipment_tree_id`
- `space_id`
- `status`，取值为 `running | stopped | fault | maintenance`
- `location`
- `remark`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/equipments" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"code\":\"EQ-OPENCLAW-001\",\"name\":\"演示配电柜\",\"equipment_tree_id\":1,\"space_id\":1,\"status\":\"running\",\"location\":\"一层机房\"}"
```

### 3.3 设备点位

- `POST /tags`
- `PUT /tags/{tag_id}`
- `DELETE /tags/{tag_id}`

核心字段：

- `code`
- `name`
- `tag_type`
- `unit`
- `equipment_id`

## 4. EMS 数据接口

### 4.1 电量历史数据

- `POST /ems-data/electricity`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/ems-data/electricity" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"tag_id\":1,\"log_time\":\"2026-04-27T10:00:00\",\"tag_value\":42.5}"
```

### 4.2 模拟数据

- `POST /ems-data/mock`

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/ems-data/mock" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"days\":7}"
```

## 5. 维修工单

- `POST /cmms/repair-orders`
- `PUT /cmms/repair-orders/{order_id}`
- `DELETE /cmms/repair-orders/{order_id}`

创建工单常用字段：

- `order_no`
- `title`
- `description`
- `equipment_id`
- `space_id`
- `priority`
- `status`
- `source`
- `reported_by`
- `assignee_name`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/cmms/repair-orders" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"order_no\":\"WO-OPENCLAW-001\",\"title\":\"温升告警巡检\",\"description\":\"请检查柜内接线温升\",\"equipment_id\":1,\"space_id\":1,\"priority\":\"high\",\"status\":\"pending\",\"source\":\"manual\",\"reported_by\":\"openclaw\"}"
```

## 6. 系统管理

### 6.1 用户

- `POST /system/users`
- `PUT /system/users/{user_id}`
- `DELETE /system/users/{user_id}`
- `PUT /system/users/{user_id}/roles`

示例：创建用户

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/system/users" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"username\":\"operator_a\",\"real_name\":\"值班员A\",\"is_active\":true,\"password\":\"operator123\"}"
```

示例：绑定角色

```powershell
curl.exe -X PUT "http://127.0.0.1:8000/api/system/users/2/roles" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"role_ids\":[1]}"
```

### 6.2 角色

- `POST /system/roles`
- `PUT /system/roles/{role_id}`
- `DELETE /system/roles/{role_id}`

示例：

```powershell
curl.exe -X POST "http://127.0.0.1:8000/api/system/roles" `
  -H "Authorization: Bearer <TOKEN>" `
  -H "Content-Type: application/json" `
  -d "{\"code\":\"ops_shift\",\"name\":\"运维值班\",\"is_active\":true,\"remark\":\"OpenClaw 创建\"}"
```
