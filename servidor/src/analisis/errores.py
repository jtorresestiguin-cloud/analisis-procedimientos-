"""Mensajes de validación en español para la interfaz."""
from __future__ import annotations

from typing import Any

MENSAJES = {
    "missing": "Campo obligatorio",
    "string_too_short": "No puede estar vacío",
    "string_pattern_mismatch": "Formato no válido",
    "literal_error": "Valor no permitido",
    "extra_forbidden": "Campo no reconocido",
    "int_parsing": "Debe ser un número entero",
    "int_type": "Debe ser un número entero",
    "int_from_float": "Debe ser un número entero",
    "float_parsing": "Debe ser un número",
    "float_type": "Debe ser un número",
    "bool_parsing": "Debe ser sí o no",
    "bool_type": "Debe ser sí o no",
    "list_type": "Debe ser una lista",
    "model_type": "Formato no válido",
}


def _num(v: Any) -> str:
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return f"{v:,}".replace(",", ".") if isinstance(v, int) else str(v).replace(".", ",")


def traducir(err: dict) -> dict:
    tipo, ctx = err.get("type", ""), err.get("ctx") or {}
    if tipo == "greater_than_equal":
        msg = f"Debe ser mayor o igual que {_num(ctx.get('ge'))}"
    elif tipo == "less_than_equal":
        msg = f"Debe ser menor o igual que {_num(ctx.get('le'))}"
    elif tipo == "string_too_long":
        msg = f"Admite como máximo {ctx.get('max_length')} caracteres"
    elif tipo == "value_error":
        msg = str(err.get("msg", "")).removeprefix("Value error, ")
    else:
        msg = MENSAJES.get(tipo, err.get("msg", "Valor no válido"))
    loc = [str(p) for p in err.get("loc", ()) if p != "body"]
    return {"campo": ".".join(loc), "mensaje": msg}


def respuesta(errores: list[dict]) -> dict:
    """Las comprobaciones de coherencia llegan juntas, separadas por «; »: se devuelven por separado."""
    salida = []
    for e in errores:
        t = traducir(e)
        salida += [{"campo": t["campo"], "mensaje": m} for m in t["mensaje"].split("; ")]
    return {"detalle": "Hay datos que revisar", "errores": salida}
