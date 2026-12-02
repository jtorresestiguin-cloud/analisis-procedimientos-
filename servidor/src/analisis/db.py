"""Conexión a la base de datos (SQLite por defecto; PostgreSQL en producción)."""
from __future__ import annotations

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def crear_motor(url: str) -> Engine:
    if url.startswith("sqlite"):
        return create_engine(url, connect_args={"check_same_thread": False})
    return create_engine(url, pool_pre_ping=True)


class BaseDeDatos:
    def __init__(self, url: str) -> None:
        self.motor = crear_motor(url)
        self.sesiones = sessionmaker(self.motor, expire_on_commit=False)

    def crear_tablas(self) -> None:
        from . import modelos  # noqa: F401  (registra las tablas)
        Base.metadata.create_all(self.motor)

    def sesion(self) -> Iterator[Session]:
        with self.sesiones() as s:
            yield s
