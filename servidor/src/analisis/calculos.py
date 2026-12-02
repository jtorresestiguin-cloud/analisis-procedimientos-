"""Cálculos inmediatos sobre la configuración: plazos, costes, capacidad y cargas.

No simulan el paso del tiempo (eso lo hará el motor de simulación); sirven para comprobar,
mientras se configura, si cada fase tiene personal suficiente para la entrada media.
"""
from __future__ import annotations

from .esquemas import ConfigProcedimiento, Fase


def plazo_dias_habiles(cfg: ConfigProcedimiento) -> int:
    g = cfg.general
    if g.unidad_plazo == "meses":
        return round(g.plazo * g.dias_habiles_anuales / 12)
    if g.unidad_plazo == "naturales":
        return round(g.plazo * g.dias_habiles_anuales / 365)
    return g.plazo


def minutos_efectivos(f: Fase) -> float:
    """Las solicitudes que se subsanan se revisan dos veces."""
    return f.minutos * (1 + (f.subsanacion.pct / 100 if f.subsanacion else 0))


def resumen(cfg: ConfigProcedimiento) -> dict:
    g = cfg.general
    costes = {gr.id: gr.coste_anual for gr in cfg.grupos}
    entrada = g.solicitudes_anuales / g.dias_habiles_anuales
    fases = []
    for f in cfg.fases:
        if not f.activa:
            continue
        personas = sum(a.personas for a in f.personal)
        coste_personal = sum(a.personas * costes[a.grupo] for a in f.personal)
        imputado = coste_personal * f.dedicacion / 100
        mef = minutos_efectivos(f)
        capacidad = personas * f.dedicacion / 100 * g.jornada_minutos / mef if mef > 0 else None
        carga = entrada * f.pct_aplica / 100
        fases.append({
            "id": f.id, "nombre": f.nombre, "personas": personas,
            "coste_anual_personal": round(coste_personal, 2), "coste_imputado": round(imputado, 2),
            "coste_hora": round(coste_personal / personas / g.horas_anuales, 2) if personas else 0,
            "minutos_efectivos": round(mef, 2),
            "capacidad_diaria": round(capacidad, 2) if capacidad is not None else None,
            "carga_diaria": round(carga, 2),
            "utilizacion": round(carga / capacidad, 4) if capacidad else (0 if carga == 0 else None),
        })
    tipos = {t.n: t.coste_unitario for t in cfg.tipos_carga}
    detalle = [{"id": c.id, "coste_unitario": tipos[c.tipo], "coste_expediente": round(tipos[c.tipo] * c.cantidad, 2)}
               for c in cfg.cargas]
    por_exp = sum(d["coste_expediente"] for d in detalle)
    total = sum(f["coste_imputado"] for f in fases)
    return {
        "plazo_dias_habiles": plazo_dias_habiles(cfg),
        "entrada_diaria_media": round(entrada, 2),
        "fases": fases,
        "coste_personal_anual": round(total, 2),
        "coste_por_expediente": round(total / g.solicitudes_anuales, 2) if g.solicitudes_anuales else None,
        "cargas": {"por_expediente": round(por_exp, 2), "anual": round(por_exp * g.solicitudes_anuales, 2), "detalle": detalle},
    }
