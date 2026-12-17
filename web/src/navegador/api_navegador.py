"""API del modo navegador (versión publicada en GitHub Pages).

Reproduce las rutas de servidor/src/analisis/api.py usando los mismos esquemas, catálogo y cálculos,
pero guarda los procedimientos en el almacenamiento del navegador en lugar de en una base de datos.
Si cambia api.py, hay que mantener aquí el mismo comportamiento.
"""
from __future__ import annotations

import json
import re
from datetime import datetime, timezone

from pydantic import ValidationError

from analisis import calculos, catalogo, errores
from analisis.esquemas import ConfigProcedimiento, GuardarProcedimiento, NuevoProcedimiento


def _ahora() -> str:
    return datetime.now(timezone.utc).isoformat()


def _resp(estado: int, cuerpo=None) -> tuple[int, object]:
    return estado, cuerpo


def _completo(p: dict) -> dict:
    return {k: p[k] for k in ("id", "version", "creado", "actualizado", "config")}


def _nuevo(almacen: dict, cfg: ConfigProcedimiento) -> dict:
    almacen["siguiente"] = almacen.get("siguiente", 1)
    pid = almacen["siguiente"]
    almacen["siguiente"] += 1
    t = _ahora()
    p = {"id": pid, "version": 1, "creado": t, "actualizado": t, "config": cfg.model_dump(mode="json")}
    almacen.setdefault("procedimientos", {})[str(pid)] = p
    return p


def _rutear(metodo: str, ruta: str, cuerpo, almacen: dict) -> tuple[int, object]:
    procs: dict = almacen.setdefault("procedimientos", {})
    ruta, _, consulta = ruta.partition("?")
    if metodo == "GET" and ruta == "/salud":
        return _resp(200, {"estado": "ok"})
    if metodo == "GET" and ruta == "/catalogo":
        return _resp(200, {"fases": catalogo.FASES, "grupos": catalogo.GRUPOS,
                           "tipos_carga": catalogo.tipos_carga(), "medidas": catalogo.MEDIDAS})
    if ruta == "/procedimientos":
        if metodo == "GET":
            q = ""
            for par in consulta.split("&"):
                if par.startswith("q="):
                    from urllib.parse import unquote_plus
                    q = unquote_plus(par[2:])
            lista = sorted(procs.values(), key=lambda p: p["actualizado"], reverse=True)
            if q:
                lista = [p for p in lista if q.lower() in p["config"]["general"]["nombre"].lower()
                         or p["config"]["general"]["sia"] == q]
            return _resp(200, [{"id": p["id"], "nombre": p["config"]["general"]["nombre"],
                                "organo": p["config"]["general"]["organo"], "sia": p["config"]["general"]["sia"],
                                "fases_activas": sum(1 for f in p["config"]["fases"] if f.get("activa")),
                                "actualizado": p["actualizado"]} for p in lista])
        if metodo == "POST":
            datos = NuevoProcedimiento.model_validate(cuerpo)
            return _resp(201, _completo(_nuevo(almacen, catalogo.PLANTILLAS[datos.plantilla](datos.nombre))))
    if ruta == "/resumen" and metodo == "POST":
        return _resp(200, calculos.resumen(ConfigProcedimiento.model_validate(cuerpo)))

    m = re.fullmatch(r"/procedimientos/(\d+)(/duplicar|/resumen)?", ruta)
    if m:
        p = procs.get(m.group(1))
        if p is None:
            return _resp(404, {"detalle": "No existe ese procedimiento"})
        sub = m.group(2)
        if sub is None and metodo == "GET":
            return _resp(200, _completo(p))
        if sub is None and metodo == "PUT":
            datos = GuardarProcedimiento.model_validate(cuerpo)
            if datos.version != p["version"]:
                return _resp(409, {"detalle": "Hay una versión más reciente guardada (quizá en otra pestaña). Recarga para verla."})
            p["config"] = datos.config.model_dump(mode="json")
            p["version"] += 1
            p["actualizado"] = _ahora()
            return _resp(200, _completo(p))
        if sub is None and metodo == "DELETE":
            del procs[m.group(1)]
            return _resp(204)
        if sub == "/duplicar" and metodo == "POST":
            cfg = ConfigProcedimiento.model_validate(p["config"])
            cfg.general.nombre = f"{cfg.general.nombre} (copia)"[:300]
            return _resp(201, _completo(_nuevo(almacen, cfg)))
        if sub == "/resumen" and metodo == "GET":
            return _resp(200, calculos.resumen(ConfigProcedimiento.model_validate(p["config"])))
    return _resp(404, {"detalle": "Ruta no encontrada"})


def atender(metodo: str, ruta: str, cuerpo_json: str, almacen_json: str) -> str:
    """Devuelve un JSON con el estado HTTP, el cuerpo de la respuesta y el almacén actualizado."""
    almacen = json.loads(almacen_json) if almacen_json else {}
    cuerpo = json.loads(cuerpo_json) if cuerpo_json else None
    try:
        estado, resp = _rutear(metodo, ruta, cuerpo, almacen)
    except ValidationError as e:
        estado, resp = 422, errores.respuesta(e.errors())
    return json.dumps({"estado": estado, "cuerpo": resp, "almacen": almacen}, ensure_ascii=False)
