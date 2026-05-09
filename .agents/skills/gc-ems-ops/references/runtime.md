# Runtime Reference

## Environment Variables

```env
APP_NAME=GC-EMS-DNGL-FastAPI
APP_ENV=dev
SECRET_KEY=change-me
DATABASE_URL=sqlite:///./data/dev.db
MYSQL_DATABASE_URL=mysql+pymysql://root:password@127.0.0.1:3306/gc_ems_dngl?charset=utf8mb4
ACCESS_TOKEN_EXPIRE_MINUTES=1440
```

## Commands

```powershell
uv sync
uv run uvicorn app.main:app --reload
uv run pytest
```

## Database Modes

- Development: `sqlite:///./data/dev.db`
- MySQL integration: `mysql+pymysql://...`

## Deployment Notes

- Run FastAPI with Uvicorn.
- Put Nginx in front for production-style reverse proxy.
- Keep static files served by FastAPI for P0 unless a separate web server is introduced.
