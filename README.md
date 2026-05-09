# GC-EMS-DNGL-FastAPI

GC-EMS-DNGL-FastAPI 是一个面向能源管理场景的 FastAPI 后端项目，覆盖设备、点位、能耗数据、统计分析、基础参数与系统管理等核心能力。

## 项目定位

该仓库不仅包含业务代码，还包含一套用于 OpenClaw 接入和调度本系统的项目级 Skill。

也就是说，这个仓库的用途分为两部分：

1. 作为 GC-EMS 系统的后端代码仓库使用。
2. 作为 OpenClaw 接入 GC-EMS 时的能力仓库使用。

## OpenClaw 接入说明

仓库中已经包含 OpenClaw 对接本系统所需的对应 Skill：

- `.agents/skills/gc-ems-manager`

这个 Skill 的作用是让 OpenClaw 能够围绕 GC-EMS 的业务结构执行查询、统计、分析和管理类任务，并按照约定区分：

- 查询、统计、分析任务：优先走数据库只读查询
- 新增、修改、删除任务：优先走 REST API

Skill 内还附带了配套参考资料：

- `references/API_DOC.md`
- `references/DATABASE_DOC.md`
- `references/TASK_PATTERNS.md`

如果你要把该项目接入 OpenClaw，除了部署系统本身，还应同时保留这套 Skill。

## 仓库结构

```text
GC-EMS-DNGL-FastAPI/
  .agents/
    skills/
      gc-ems-manager/
      gc-ems-data-modeling/
      gc-ems-fastapi-dev/
      gc-ems-ops/
      gc-ems-testing/
      gc-ems-ui-builder/
  .codex/
  app/
  scripts/
  tests/
  data/
  README.md
  pyproject.toml
```

说明：

- `gc-ems-manager` 是 OpenClaw 接入本系统时直接对应的 Skill。
- 其余 `.agents/skills/*` 和 `.codex/*` 是项目协作、开发、测试和实现时使用的配套能力配置。

## 主要功能

当前仓库覆盖的后端能力包括：

- 登录认证与基础用户态接口
- 首页看板与统计汇总
- 设备分类、设备档案、设备点位管理
- 电量能耗数据查询、写入与模拟数据生成
- 能源费率相关管理
- 系统管理、标签、空间、消息、监控等扩展模块

## 本地启动

```powershell
uv sync
uv run uvicorn app.main:app --reload
```

默认地址：

- 系统首页：http://127.0.0.1:8000
- API 文档：http://127.0.0.1:8000/docs
- 健康检查：http://127.0.0.1:8000/api/health

## 测试

```powershell
uv run pytest
```

## 配置说明

仓库中提交的是 `.env.example`，不提交本地 `.env`。

当前 `.gitignore` 已排除以下本地内容：

- `.env`
- `.venv/`
- `.pytest_cache/`
- `data/*.db`

如果你要本地运行，请自行复制 `.env.example` 并按环境填写配置。

## 发布说明

这个公开仓库当前包含两类内容：

- GC-EMS FastAPI 业务代码
- OpenClaw 接入本系统所需的 Skill 与协作配置

如果你的使用目标只是运行后端代码，可以只关注 `app/`、`scripts/`、`tests/` 和运行配置。
如果你的使用目标是让 OpenClaw 直接接入 GC-EMS，则应同时关注 `.agents/skills/gc-ems-manager`。
