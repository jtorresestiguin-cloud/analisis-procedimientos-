"""Rutas de la API REST."""
from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from . import calculos, catalogo
from .esquemas import (ConfigProcedimiento, GuardarProcedimiento, NuevoProcedimiento, ProcedimientoCompleto,
                       ProcedimientoResumen)
from .modelos import Procedimiento, ahora

router = APIRouter(prefix="/api")


def sesion(request: Request):
    yield from request.app.state.db.sesion()


SesionDep = Annotated[Session, Depends(sesion)]


def _obtener(s: Session, pid: int) -> Procedimiento:
    p = s.get(Procedimiento, pid)
    if p is None:
        raise HTTPException(404, "No existe ese procedimiento")
    return p


def _completo(p: Procedimiento) -> ProcedimientoCompleto:
    return ProcedimientoCompleto(id=p.id, version=p.version, creado=p.creado, actualizado=p.actualizado,
                                 config=ConfigProcedimiento.model_validate(p.config))


def _volcar(p: Procedimiento, cfg: ConfigProcedimiento) -> None:
    p.config = cfg.model_dump(mode="json")
    p.nombre, p.organo, p.sia = cfg.general.nombre, cfg.general.organo, cfg.general.sia


@router.get("/salud")
def salud() -> dict:
    return {"estado": "ok"}


@router.get("/catalogo")
def ver_catalogo() -> dict:
    """Fases, grupos, tipos de carga y medidas de referencia para añadir a un procedimiento."""
    return {"fases": catalogo.FASES, "grupos": catalogo.GRUPOS, "tipos_carga": catalogo.tipos_carga(),
            "medidas": catalogo.MEDIDAS}


@router.get("/procedimientos", response_model=list[ProcedimientoResumen])
def listar(s: SesionDep, q: str = "") -> list[ProcedimientoResumen]:
    consulta = select(Procedimiento).order_by(Procedimiento.actualizado.desc())
    if q:
        consulta = consulta.where(func.lower(Procedimiento.nombre).contains(q.lower()) | (Procedimiento.sia == q))
    return [ProcedimientoResumen(id=p.id, nombre=p.nombre, organo=p.organo, sia=p.sia, actualizado=p.actualizado,
                                 fases_activas=sum(1 for f in p.config["fases"] if f.get("activa")))
            for p in s.scalars(consulta)]


@router.post("/procedimientos", response_model=ProcedimientoCompleto, status_code=201)
def crear(datos: NuevoProcedimiento, s: SesionDep) -> ProcedimientoCompleto:
    cfg = catalogo.PLANTILLAS[datos.plantilla](datos.nombre)
    p = Procedimiento()
    _volcar(p, cfg)
    s.add(p)
    s.commit()
    return _completo(p)


@router.get("/procedimientos/{pid}", response_model=ProcedimientoCompleto)
def leer(pid: int, s: SesionDep) -> ProcedimientoCompleto:
    return _completo(_obtener(s, pid))


@router.put("/procedimientos/{pid}", response_model=ProcedimientoCompleto)
def guardar(pid: int, datos: GuardarProcedimiento, s: SesionDep) -> ProcedimientoCompleto:
    p = _obtener(s, pid)
    if datos.version != p.version:
        raise HTTPException(409, "Otra persona ha guardado cambios en este procedimiento. Recarga para ver la última versión.")
    _volcar(p, datos.config)
    p.version += 1
    p.actualizado = ahora()
    s.commit()
    return _completo(p)


@router.post("/procedimientos/{pid}/duplicar", response_model=ProcedimientoCompleto, status_code=201)
def duplicar(pid: int, s: SesionDep) -> ProcedimientoCompleto:
    cfg = ConfigProcedimiento.model_validate(_obtener(s, pid).config)
    cfg.general.nombre = f"{cfg.general.nombre} (copia)"[:300]
    p = Procedimiento()
    _volcar(p, cfg)
    s.add(p)
    s.commit()
    return _completo(p)


@router.delete("/procedimientos/{pid}", status_code=204)
def borrar(pid: int, s: SesionDep) -> Response:
    s.delete(_obtener(s, pid))
    s.commit()
    return Response(status_code=204)


@router.get("/procedimientos/{pid}/resumen")
def ver_resumen(pid: int, s: SesionDep) -> dict:
    return calculos.resumen(ConfigProcedimiento.model_validate(_obtener(s, pid).config))


@router.post("/resumen")
def calcular_resumen(cfg: ConfigProcedimiento) -> dict:
    """Resumen de una configuración aún sin guardar (vista previa mientras se edita)."""
    return calculos.resumen(cfg)
