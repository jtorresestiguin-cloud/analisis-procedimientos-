"""Modelo de datos de un formulario y carga desde YAML.

Un formulario se describe con un fichero YAML con dos claves principales:

    formulario:   metadatos (título, organismo, procedimiento, RGPD...)
    secciones:    lista de secciones; cada una con sus campos, o bien
                  ``incluir: <bloque>`` para reutilizar un bloque estándar.
"""

from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

DIR_PLANTILLAS = Path(__file__).parent / "plantillas"
DIR_BLOQUES = DIR_PLANTILLAS / "bloques"
DIR_PROCEDIMIENTOS = DIR_PLANTILLAS / "procedimientos"

# Tipos de campo admitidos y si llevan un control rellenable.
TIPOS_CAMPO = {
    "texto",          # línea de texto libre
    "texto_largo",    # texto multilínea
    "numero",         # número (con decimales opcionales)
    "importe",        # importe en euros, formato 1.234,56 €
    "fecha",          # dd/mm/aaaa
    "email",
    "telefono",
    "nif",            # DNI / NIE / CIF con validación de letra de control
    "cp",             # código postal español
    "iban",           # IBAN con validación módulo 97
    "casilla",        # una casilla de verificación
    "casillas",       # varias casillas (selección múltiple)
    "opciones",       # botones de opción (selección única)
    "lista",          # desplegable
    "tabla",          # tabla con filas rellenables
    "firma",          # campo de firma digital (/Sig) + recuadro
    "informativo",    # texto informativo (no rellenable)
    "tabla_info",     # tabla informativa de dos columnas (p. ej. RGPD)
}

TIPOS_SIN_ETIQUETA_SUPERIOR = {"casilla", "informativo", "tabla_info"}


class ErrorDefinicion(ValueError):
    """La definición del formulario no es válida."""


@dataclass
class Opcion:
    valor: str
    etiqueta: str


@dataclass
class Columna:
    etiqueta: str
    ancho: float = 1.0
    tipo: str = "texto"


@dataclass
class Campo:
    id: str
    tipo: str = "texto"
    etiqueta: str = ""
    obligatorio: bool = False
    ancho: int = 12
    ayuda: str = ""
    nueva_fila: bool = False
    valor: Any = None
    lineas: int = 3
    max: int | None = None
    decimales: int = 0
    opciones: list[Opcion] = field(default_factory=list)
    columnas_opciones: int | None = None
    columnas: list[Columna] = field(default_factory=list)
    filas: int = 3
    texto: str = ""
    filas_info: list[tuple[str, str]] = field(default_factory=list)
    alto: float | None = None


@dataclass
class Seccion:
    id: str
    titulo: str
    descripcion: str = ""
    campos: list[Campo] = field(default_factory=list)
    opcional: bool = False
    pregunta: str = ""
    salto_pagina: bool = False
    mantener_junta: bool = False


@dataclass
class Formulario:
    titulo: str
    subtitulo: str = ""
    organismo: dict[str, Any] = field(default_factory=dict)
    procedimiento: dict[str, Any] = field(default_factory=dict)
    proteccion_datos: dict[str, Any] = field(default_factory=dict)
    registro: bool = True
    pie: str = ""
    version: str = ""
    color: str = "#1F3A5F"
    secciones: list[Seccion] = field(default_factory=list)
    avisos: list[str] = field(default_factory=list)

    # --- utilidades -------------------------------------------------------
    def nombres_campos(self) -> list[str]:
        return [nombre_campo(s, c) for s in self.secciones for c in s.campos
                if c.tipo not in ("informativo", "tabla_info")]


def nombre_campo(seccion: Seccion, campo: Campo) -> str:
    """Nombre del campo AcroForm (sin puntos: el punto es jerárquico en PDF)."""
    return f"{seccion.id}_{campo.id}"


# --------------------------------------------------------------------------
# Carga
# --------------------------------------------------------------------------

_RE_ID = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_RE_VAR = re.compile(r"\{\{\s*([\w.]+)\s*\}\}")


def listar_bloques() -> list[str]:
    return sorted(p.stem for p in DIR_BLOQUES.glob("*.yaml"))


def listar_procedimientos() -> dict[str, str]:
    """Devuelve {clave: título} de las plantillas de procedimiento."""
    res = {}
    for p in sorted(DIR_PROCEDIMIENTOS.glob("*.yaml")):
        datos = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        res[p.stem] = (datos.get("formulario") or {}).get("titulo", p.stem)
    return res


def ruta_procedimiento(clave: str) -> Path:
    ruta = DIR_PROCEDIMIENTOS / f"{clave}.yaml"
    if not ruta.exists():
        raise ErrorDefinicion(
            f"No existe la plantilla de procedimiento '{clave}'. "
            f"Disponibles: {', '.join(listar_procedimientos())}")
    return ruta


def cargar_bloque(nombre: str) -> dict:
    ruta = DIR_BLOQUES / f"{nombre}.yaml"
    if not ruta.exists():
        raise ErrorDefinicion(
            f"No existe el bloque '{nombre}'. Disponibles: {', '.join(listar_bloques())}")
    return yaml.safe_load(ruta.read_text(encoding="utf-8"))


def expandir_secciones(secciones: list[dict]) -> list[dict]:
    """Sustituye las entradas ``incluir:`` por el bloque correspondiente.

    Sobre un bloque incluido se puede:
      - sobrescribir claves de la sección (titulo, descripcion, opcional...)
      - ``omitir: [id_campo, ...]`` para quitar campos
      - ``campos_adicionales: [...]`` para añadir campos al final
      - ``modificar: {id_campo: {clave: valor}}`` para ajustar campos
    """
    resultado = []
    for i, sec in enumerate(secciones or []):
        if not isinstance(sec, dict):
            raise ErrorDefinicion(f"La sección nº {i + 1} no es un diccionario")
        sec = copy.deepcopy(sec)
        if "incluir" in sec:
            base = copy.deepcopy(cargar_bloque(sec.pop("incluir")))
            omitir = set(sec.pop("omitir", []) or [])
            adicionales = sec.pop("campos_adicionales", []) or []
            modificar = sec.pop("modificar", {}) or {}
            campos = [c for c in base.get("campos", []) if c.get("id") not in omitir]
            for c in campos:
                c.update(modificar.get(c.get("id"), {}))
            base["campos"] = campos + adicionales
            base.update(sec)
            sec = base
        resultado.append(sec)
    return resultado


def _aplanar(d: dict, prefijo: str = "") -> dict[str, str]:
    plano = {}
    for k, v in (d or {}).items():
        clave = f"{prefijo}{k}"
        if isinstance(v, dict):
            plano.update(_aplanar(v, clave + "."))
        elif v is not None:
            plano[clave] = str(v)
    return plano


class Contexto(dict):
    """Variables ``{{clave}}`` disponibles en los textos; anota las que faltan."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.faltan: set[str] = set()

    def resolver(self):
        for _ in range(3):  # permite referencias anidadas sencillas
            for k, v in list(self.items()):
                self[k] = _RE_VAR.sub(lambda m: self.get(m.group(1), m.group(0)), v)


def _sustituir(texto: str, contexto: "Contexto") -> str:
    def rep(m):
        if m.group(1) in contexto and contexto[m.group(1)]:
            return contexto[m.group(1)]
        contexto.faltan.add(m.group(1))
        return ""
    return _RE_VAR.sub(rep, texto or "")


def _opciones(raw, ubicacion: str) -> list[Opcion]:
    res = []
    for o in raw or []:
        if isinstance(o, dict):
            etiqueta = str(o.get("etiqueta", o.get("valor", "")))
            valor = str(o.get("valor", etiqueta))
        else:
            etiqueta = valor = str(o)
        res.append(Opcion(valor=valor, etiqueta=etiqueta))
    if not res:
        raise ErrorDefinicion(f"{ubicacion}: el tipo requiere 'opciones'")
    return res


def _campo(raw: dict, ubicacion: str, ctx: Contexto) -> Campo:
    if not isinstance(raw, dict) or "id" not in raw:
        raise ErrorDefinicion(f"{ubicacion}: cada campo necesita un 'id'")
    cid = str(raw["id"])
    ubic = f"{ubicacion} > campo '{cid}'"
    if not _RE_ID.match(cid):
        raise ErrorDefinicion(f"{ubic}: el id solo puede tener letras, números y '_'")
    tipo = raw.get("tipo", "texto")
    if tipo not in TIPOS_CAMPO:
        raise ErrorDefinicion(
            f"{ubic}: tipo '{tipo}' desconocido. Tipos válidos: {', '.join(sorted(TIPOS_CAMPO))}")
    ancho = int(raw.get("ancho", 12))
    if not 1 <= ancho <= 12:
        raise ErrorDefinicion(f"{ubic}: 'ancho' debe estar entre 1 y 12 (columnas)")

    campo = Campo(
        id=cid, tipo=tipo,
        etiqueta=_sustituir(str(raw.get("etiqueta", "")), ctx),
        obligatorio=bool(raw.get("obligatorio", False)),
        ancho=ancho,
        ayuda=str(raw.get("ayuda", "")),
        nueva_fila=bool(raw.get("nueva_fila", False)),
        valor=raw.get("valor"),
        lineas=int(raw.get("lineas", 3)),
        max=raw.get("max"),
        decimales=int(raw.get("decimales", 0)),
        columnas_opciones=raw.get("columnas_opciones"),
        filas=int(raw.get("filas", 3)) if tipo == "tabla" else 3,
        texto=_sustituir(str(raw.get("texto", "")), ctx),
        alto=raw.get("alto"),
    )
    if tipo in ("casillas", "opciones", "lista"):
        campo.opciones = _opciones(raw.get("opciones"), ubic)
        for o in campo.opciones:
            o.etiqueta = _sustituir(o.etiqueta, ctx)
    if tipo == "tabla":
        cols = raw.get("columnas") or []
        if not cols:
            raise ErrorDefinicion(f"{ubic}: una tabla necesita 'columnas'")
        for c in cols:
            if isinstance(c, dict):
                campo.columnas.append(Columna(etiqueta=str(c.get("etiqueta", "")),
                                              ancho=float(c.get("ancho", 1)),
                                              tipo=c.get("tipo", "texto")))
            else:
                campo.columnas.append(Columna(etiqueta=str(c)))
    if tipo == "tabla_info":
        filas = raw.get("filas") or []
        if not filas:
            raise ErrorDefinicion(f"{ubic}: 'tabla_info' necesita 'filas'")
        for f in filas:
            if isinstance(f, dict):
                k, v = f.get("titulo", ""), f.get("texto", "")
            else:
                k, v = f
            campo.filas_info.append((_sustituir(str(k), ctx), _sustituir(str(v), ctx)))
    if tipo == "informativo" and not campo.texto:
        raise ErrorDefinicion(f"{ubic}: el campo informativo necesita 'texto'")
    return campo


def desde_dict(datos: dict, incluir_opcionales: dict[str, bool] | None = None) -> Formulario:
    """Construye un Formulario a partir del diccionario cargado del YAML.

    ``incluir_opcionales`` permite activar/desactivar secciones opcionales
    por id (por defecto, las opcionales se incluyen salvo ``incluida: false``).
    """
    if not isinstance(datos, dict) or "formulario" not in datos:
        raise ErrorDefinicion("Falta la clave raíz 'formulario'")
    meta = datos["formulario"] or {}
    if not meta.get("titulo"):
        raise ErrorDefinicion("'formulario.titulo' es obligatorio")

    ctx = Contexto(_aplanar({k: v for k, v in meta.items() if isinstance(v, dict)}))
    ctx.update({k: str(v) for k, v in meta.items() if isinstance(v, (str, int, float))})
    ctx.resolver()

    form = Formulario(
        titulo=str(meta["titulo"]),
        subtitulo=str(meta.get("subtitulo", "")),
        organismo=meta.get("organismo") or {},
        procedimiento=meta.get("procedimiento") or {},
        proteccion_datos=meta.get("proteccion_datos") or {},
        registro=bool(meta.get("registro", True)),
        pie=_sustituir(str(meta.get("pie", "")), ctx),
        version=str(meta.get("version", "")),
        color=str(meta.get("color", "#1F3A5F")),
    )

    ids_sec = set()
    for i, raw in enumerate(expandir_secciones(datos.get("secciones"))):
        sid = str(raw.get("id", f"seccion{i + 1}"))
        ubic = f"Sección '{sid}'"
        if not _RE_ID.match(sid):
            raise ErrorDefinicion(f"{ubic}: el id solo puede tener letras, números y '_'")
        if sid in ids_sec:
            raise ErrorDefinicion(f"{ubic}: id de sección duplicado")
        ids_sec.add(sid)

        opcional = bool(raw.get("opcional", False))
        incluida = raw.get("incluida", True)
        if incluir_opcionales and sid in incluir_opcionales:
            incluida = incluir_opcionales[sid]
        if opcional and not incluida:
            continue

        sec = Seccion(
            id=sid,
            titulo=_sustituir(str(raw.get("titulo", sid)), ctx),
            descripcion=_sustituir(str(raw.get("descripcion", "")), ctx),
            opcional=opcional,
            pregunta=str(raw.get("pregunta", "")),
            salto_pagina=bool(raw.get("salto_pagina", False)),
            mantener_junta=bool(raw.get("mantener_junta", False)),
        )
        ids_campo = set()
        for raw_c in raw.get("campos") or []:
            c = _campo(raw_c, ubic, ctx)
            if c.id in ids_campo:
                raise ErrorDefinicion(f"{ubic}: id de campo duplicado '{c.id}'")
            ids_campo.add(c.id)
            sec.campos.append(c)
        if not sec.campos:
            raise ErrorDefinicion(f"{ubic}: la sección no tiene campos")
        form.secciones.append(sec)

    if not form.secciones:
        raise ErrorDefinicion("El formulario no tiene secciones")
    form.avisos = [f"Variable sin definir: {{{{{v}}}}}" for v in sorted(ctx.faltan)]
    return form


def cargar(ruta: str | Path, incluir_opcionales: dict[str, bool] | None = None) -> Formulario:
    ruta = Path(ruta)
    try:
        datos = yaml.safe_load(ruta.read_text(encoding="utf-8"))
    except yaml.YAMLError as e:
        raise ErrorDefinicion(f"YAML no válido en {ruta}: {e}") from e
    return desde_dict(datos, incluir_opcionales)
