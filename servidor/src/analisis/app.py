"""Aplicación FastAPI: API en /api y, si está compilada, la interfaz web en /."""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError

from . import __version__, errores
from .api import router
from .db import BaseDeDatos

RAIZ = Path(__file__).resolve().parents[3]


def url_por_defecto() -> str:
    carpeta = Path(os.environ.get("ANALISIS_DATOS", RAIZ / "datos"))
    carpeta.mkdir(parents=True, exist_ok=True)
    return f"sqlite:///{carpeta / 'analisis.db'}"


def crear_app(db_url: str | None = None, web_dir: Path | None = None) -> FastAPI:
    app = FastAPI(title="Análisis de procedimientos", version=__version__)
    app.state.db = BaseDeDatos(db_url or os.environ.get("ANALISIS_DB_URL") or url_por_defecto())
    app.state.db.crear_tablas()

    @app.exception_handler(RequestValidationError)
    async def _validacion(_: Request, exc: RequestValidationError) -> JSONResponse:
        return JSONResponse(errores.respuesta(list(exc.errors())), status_code=422)

    @app.exception_handler(ValidationError)
    async def _validacion_interna(_: Request, exc: ValidationError) -> JSONResponse:
        return JSONResponse(errores.respuesta(exc.errors()), status_code=422)

    app.include_router(router)

    web = web_dir or Path(os.environ.get("ANALISIS_WEB", RAIZ / "web" / "dist"))
    if web.is_dir():
        app.mount("/", StaticFiles(directory=web, html=True), name="web")
    return app
