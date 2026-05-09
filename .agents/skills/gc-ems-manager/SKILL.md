---
name: gc-ems-manager
description: 用于操作 GC-EMS FastAPI 电能管理系统。适用于“查设备/查点位/查能耗/做统计/做分析/看趋势/看排行/核对数据/新增区域/新增设备/修改费率/删除点位/创建工单/绑定角色”等自然语言管理任务。凡是查询、统计、分析任务，必须直连数据库并使用只读账号；凡是新增、修改、删除任务，必须调用 REST API。
user-invocable: true
metadata: {"openclaw":{"os":["win32"]}}
---

# GC-EMS 管理技能

该技能面向当前 FastAPI 版 GC-EMS 系统。

## 适用范围

- 首页看板与统计分析
- 区域、能源分类、能源费率
- 设备分类、设备档案、设备点位
- 电量历史数据与模拟数据生成
- 维修工单
- 用户、角色与角色绑定

## 路由规则

- 收到自然语言请求后，先阅读 [references/TASK_PATTERNS.md](./references/TASK_PATTERNS.md) 做意图归类，再决定走数据库还是 API。
- 查询、统计、分析、报表、列表核对：一律阅读并使用 [references/DATABASE_DOC.md](./references/DATABASE_DOC.md)，通过数据库只读查询完成。
- 新增、修改、删除、状态变更、角色绑定：一律使用 [references/API_DOC.md](./references/API_DOC.md) 中的 REST API。
- 禁止通过 GET API 代替数据库查询主流程。
- 禁止直接用 SQL 写入 MySQL。

## 工作规则

1. 查询任务必须使用数据库只读账号 `openclaw_read`。
2. 需要鉴权时先登录获取 bearer token。
3. 命令示例默认面向 Windows / PowerShell。
4. 查询逻辑删除表时，默认补上 `WHERE is_deleted = 0`，除非任务明确要求看已删除数据。
5. 开放式列表查询尽量加 `LIMIT`。
6. 写操作完成后，说明变更结果，并提醒用户刷新前端页面查看变化。
7. 遇到混合任务时，先查询确认目标，再执行写操作。
8. 遇到删除、停用、批量修改等高风险任务时，如果目标不唯一，先要求用户补充唯一标识。
9. 遇到报错时，优先按 [references/TASK_PATTERNS.md](./references/TASK_PATTERNS.md) 的失败回退规则处理。

## 参考资料

- [references/API_DOC.md](./references/API_DOC.md)：登录、CRUD、模拟数据、统计接口示例
- [references/DATABASE_DOC.md](./references/DATABASE_DOC.md)：核心表结构、关键字段、常用 SQL 模板
- [references/TASK_PATTERNS.md](./references/TASK_PATTERNS.md)：自然语言触发短语、任务模板、失败回退规则
