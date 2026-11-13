"""Asistente interactivo: configura un formulario a partir de una plantilla de
procedimiento, preguntando por el organismo, los códigos del procedimiento,
las secciones opcionales y la documentación requerida."""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Callable

import yaml

from .modelo import (cargar_bloque, desde_dict, listar_procedimientos,
                     ruta_procedimiento)

Preguntar = Callable[[str], str]


def _texto(preguntar: Preguntar, pregunta: str, defecto: str = "") -> str:
    sufijo = f" [{defecto}]" if defecto else ""
    r = preguntar(f"{pregunta}{sufijo}: ").strip()
    return r or defecto


def _si_no(preguntar: Preguntar, pregunta: str, defecto: bool = True) -> bool:
    op = "S/n" if defecto else "s/N"
    while True:
        r = preguntar(f"{pregunta} ({op}): ").strip().lower()
        if not r:
            return defecto
        if r in ("s", "si", "sí", "y", "yes"):
            return True
        if r in ("n", "no"):
            return False


def _elegir(preguntar: Preguntar, pregunta: str, opciones: list[tuple[str, str]],
            mostrar: Callable[[str], None]) -> str:
    for i, (_, etiqueta) in enumerate(opciones, start=1):
        mostrar(f"  {i}. {etiqueta}")
    while True:
        r = preguntar(f"{pregunta} [1]: ").strip() or "1"
        if r.isdigit() and 1 <= int(r) <= len(opciones):
            return opciones[int(r) - 1][0]
        for clave, _ in opciones:
            if r == clave:
                return clave


def _seccion_efectiva(sec: dict) -> dict:
    """Devuelve la sección con el bloque incluido resuelto (para leer sus propiedades)."""
    if "incluir" not in sec:
        return sec
    base = copy.deepcopy(cargar_bloque(sec["incluir"]))
    base.update({k: v for k, v in sec.items() if k != "incluir"})
    return base


def ejecutar(procedimiento: str | None = None,
             preguntar: Preguntar = input,
             mostrar: Callable[[str], None] = print) -> dict:
    """Ejecuta el asistente y devuelve la definición (dict) lista para guardar."""
    mostrar("\n=== Asistente de configuración de formularios ===\n")
    procs = listar_procedimientos()
    if not procedimiento:
        mostrar("Plantillas de procedimiento disponibles:")
        procedimiento = _elegir(preguntar, "Elija el procedimiento",
                                list(procs.items()), mostrar)
    datos = yaml.safe_load(ruta_procedimiento(procedimiento).read_text(encoding="utf-8"))
    meta = datos["formulario"]

    mostrar("\n--- Datos del formulario ---")
    meta["titulo"] = _texto(preguntar, "Título del formulario", meta.get("titulo", ""))
    meta["subtitulo"] = _texto(preguntar, "Subtítulo", meta.get("subtitulo", ""))

    mostrar("\n--- Organismo ---")
    org = meta.setdefault("organismo", {})
    org["nombre"] = _texto(preguntar, "Nombre del organismo", org.get("nombre", ""))
    org["unidad"] = _texto(preguntar, "Unidad / departamento tramitador", org.get("unidad", ""))
    org["dir3"] = _texto(preguntar, "Código DIR3 del órgano destinatario", org.get("dir3", ""))
    escudo = _texto(preguntar, "Ruta al escudo o logotipo (PNG/JPG, opcional)", org.get("escudo", ""))
    if escudo:
        org["escudo"] = escudo
    else:
        org.pop("escudo", None)

    mostrar("\n--- Procedimiento ---")
    proc = meta.setdefault("procedimiento", {})
    proc["nombre"] = _texto(preguntar, "Nombre del procedimiento", proc.get("nombre", ""))
    proc["codigo"] = _texto(preguntar, "Código interno del procedimiento", proc.get("codigo", ""))
    sia = _texto(preguntar, "Código SIA (opcional)", str(proc.get("sia", "")))
    if sia:
        proc["sia"] = sia
    else:
        proc.pop("sia", None)
    meta["registro"] = _si_no(preguntar, "¿Incluir recuadro para el sello de registro de entrada?",
                              meta.get("registro", True))

    pd = meta.setdefault("proteccion_datos", {})
    if pd:
        mostrar("\n--- Protección de datos (RGPD) ---")
        pd["finalidad"] = _texto(preguntar, "Finalidad del tratamiento", pd.get("finalidad", ""))

    # Secciones opcionales
    opcionales = []
    for sec in datos.get("secciones", []):
        efectiva = _seccion_efectiva(sec)
        if efectiva.get("opcional"):
            opcionales.append((sec, efectiva))
    if opcionales:
        mostrar("\n--- Secciones opcionales ---")
        for sec, efectiva in opcionales:
            pregunta = efectiva.get("pregunta") or f"¿Incluir la sección «{efectiva.get('titulo')}»?"
            sec["incluida"] = _si_no(preguntar, pregunta, efectiva.get("incluida", True))

    # Documentación requerida
    for sec in datos.get("secciones", []):
        if sec.get("incluir") != "documentacion" or sec.get("incluida") is False:
            continue
        mod = sec.setdefault("modificar", {}).setdefault("documentos", {})
        actuales = mod.get("opciones") or cargar_bloque("documentacion")["campos"][0]["opciones"]
        mostrar("\n--- Documentación a aportar ---")
        for d in actuales:
            mostrar(f"  · {d}")
        if not _si_no(preguntar, "¿Mantener esta lista de documentos?", True):
            nueva = _texto(preguntar, "Escriba los documentos separados por ';'")
            docs = [d.strip() for d in nueva.split(";") if d.strip()]
            if docs:
                mod["opciones"] = docs

    desde_dict(datos)  # valida la configuración resultante
    return datos


def guardar(datos: dict, ruta: str | Path) -> Path:
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    texto = yaml.safe_dump(datos, allow_unicode=True, sort_keys=False, width=100)
    ruta.write_text("# Formulario generado con el asistente de formularios-pdf.\n"
                    "# Puede editar este fichero y volver a generar el PDF con:\n"
                    f"#   formularios-pdf generar {ruta.name}\n\n" + texto, encoding="utf-8")
    return ruta
