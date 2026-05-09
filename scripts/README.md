# Runtime Scripts

Windows PowerShell scripts are provided for local development. Run them from the `GC-EMS-DNGL-FastAPI` directory.

```powershell
.\scripts\init-dev.ps1 -WithDemoData
.\scripts\run-dev.ps1
```

Defaults:

- `uv sync` runs unless `-SkipSync` is passed.
- SQLite is used by default through `DATABASE_URL=sqlite:///./data/dev.db`.
- `.env` is loaded when present; otherwise `.env.example` is used as a local default.
- `SECRET_KEY` is intentionally not fixed in `.env.example`; `dev` mode uses an ephemeral key unless you set one in `.env`.
- The default ASGI import path is `app.main:app`.

Useful options:

```powershell
.\scripts\init-dev.ps1 -WithDemoData -Days 30
.\scripts\run-dev.ps1 -Port 8010
.\scripts\run-dev.ps1 -App app.main:app -NoReload
```

For MySQL 8.0+ integration, set `DATABASE_URL` to the MySQL URL shown in `.env.example` before running the scripts.
