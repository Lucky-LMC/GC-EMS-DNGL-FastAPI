from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.config import settings
from app.core.responses import fail, success
from app.db.init_db import create_db_and_tables, ensure_demo_electricity_data, init_seed_data
from app.db.session import SessionLocal
from app.routers import (
    auth,
    cmms,
    carbon,
    dashboard,
    device_health,
    ems_data,
    energy_rates,
    energy_types,
    equipment,
    equipment_trees,
    messages,
    photovoltaic,
    spaces,
    system_admin,
    system_monitor,
    tags,
)


@asynccontextmanager
async def lifespan(_: FastAPI):
    create_db_and_tables()
    db: Session = SessionLocal()
    try:
        init_seed_data(db)
        ensure_demo_electricity_data(db)
        yield
    finally:
        db.close()


app = FastAPI(
    title=settings.app_name,
    docs_url="/docs" if settings.docs_enabled else None,
    redoc_url="/redoc" if settings.docs_enabled else None,
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allow_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "Accept"],
)

app.include_router(auth.router)
app.include_router(system_admin.router)
app.include_router(spaces.router)
app.include_router(energy_types.router)
app.include_router(equipment_trees.router)
app.include_router(equipment.router)
app.include_router(tags.router)
app.include_router(ems_data.router)
app.include_router(dashboard.router)
app.include_router(energy_rates.router)
app.include_router(cmms.router)
app.include_router(device_health.router)
app.include_router(messages.router)
app.include_router(system_monitor.router)
app.include_router(carbon.router)
app.include_router(photovoltaic.router)
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.exception_handler(RequestValidationError)
def validation_exception_handler(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content=fail("参数校验失败", code=422, data=exc.errors()))


@app.exception_handler(HTTPException)
def http_exception_handler(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content=fail(str(exc.detail), code=exc.status_code))


@app.exception_handler(StarletteHTTPException)
def starlette_http_exception_handler(_: Request, exc: StarletteHTTPException):
    return JSONResponse(status_code=exc.status_code, content=fail(str(exc.detail), code=exc.status_code))


@app.exception_handler(Exception)
def generic_exception_handler(_: Request, exc: Exception):
    status_code = getattr(exc, "status_code", 500)
    detail = getattr(exc, "detail", "服务器内部错误")
    return JSONResponse(status_code=status_code, content=fail(str(detail), code=status_code))


@app.get("/api/health")
def health():
    return success({"status": "ok", "app": settings.app_name})


@app.get("/")
def index():
    return FileResponse("app/static/index.html")
