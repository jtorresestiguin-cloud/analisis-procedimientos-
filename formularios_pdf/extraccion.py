"""Extracción y validación de los datos de un formulario PDF ya rellenado."""

from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader

from .modelo import Formulario, nombre_campo
from .validaciones import VALIDADORES_PY


RADIO = 1 << 15  # bit 16 de /Ff: botón de opción


def extraer(ruta_pdf: str | Path) -> dict[str, str | bool]:
    """Devuelve {nombre_campo: valor}. Las casillas se devuelven como bool."""
    lector = PdfReader(str(ruta_pdf))
    datos: dict[str, str | bool] = {}
    for nombre, campo in (lector.get_fields() or {}).items():
        tipo = campo.get("/FT")
        valor = campo.get("/V")
        if tipo == "/Sig":
            datos[nombre] = valor is not None
        elif tipo == "/Btn" and int(campo.get("/Ff", 0)) & RADIO:
            datos[nombre] = "" if valor in (None, "/Off") else str(valor).lstrip("/")
        elif tipo == "/Btn":
            datos[nombre] = valor not in (None, "/Off")
        else:
            datos[nombre] = "" if valor is None else str(valor).strip()
    return datos


def validar_datos(form: Formulario, datos: dict) -> list[str]:
    """Comprueba obligatorios y formatos de unos datos extraídos."""
    errores = []
    for sec in form.secciones:
        for campo in sec.campos:
            nombre = nombre_campo(sec, campo)
            if campo.tipo in ("informativo", "tabla_info", "tabla", "firma"):
                continue
            if campo.tipo == "casillas":
                marcadas = [k for k, v in datos.items() if k.startswith(nombre + "_") and v is True]
                if campo.obligatorio and len(marcadas) < len(campo.opciones):
                    errores.append(f"{campo.etiqueta or nombre}: deben marcarse todas las casillas")
                continue
            valor = datos.get(nombre)
            vacio = valor in (None, "", False)
            if campo.obligatorio and vacio:
                errores.append(f"{campo.etiqueta or nombre}: campo obligatorio vacío")
            elif not vacio and campo.tipo in VALIDADORES_PY and not VALIDADORES_PY[campo.tipo](str(valor)):
                errores.append(f"{campo.etiqueta or nombre}: valor no válido ({valor})")
    return errores
