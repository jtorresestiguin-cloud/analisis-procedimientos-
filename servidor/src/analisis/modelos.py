"""Tablas de la base de datos."""
from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def ahora() -> datetime:
    return datetime.now(timezone.utc)


class Procedimiento(Base):
    __tablename__ = "procedimientos"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    # Copias de campos de la configuración para listar y buscar sin leer el documento entero
    nombre: Mapped[str] = mapped_column(String(300), index=True)
    organo: Mapped[str] = mapped_column(String(300), default="")
    sia: Mapped[str] = mapped_column(String(9), default="", index=True)
    config: Mapped[dict] = mapped_column(JSON)
    version: Mapped[int] = mapped_column(Integer, default=1)
    creado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
    actualizado: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=ahora)
