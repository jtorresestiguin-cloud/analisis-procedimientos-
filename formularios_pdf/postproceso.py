"""Postproceso con pypdf: validaciones JavaScript, campos de firma y metadatos."""

from __future__ import annotations

import io

from pypdf import PdfReader, PdfWriter
from pypdf.generic import (ArrayObject, BooleanObject, DictionaryObject, FloatObject,
                           NameObject, NumberObject, TextStringObject)

from .maquetador import ResultadoMaquetacion


def _accion_js(codigo: str) -> DictionaryObject:
    return DictionaryObject({
        NameObject("/S"): NameObject("/JavaScript"),
        NameObject("/JS"): TextStringObject(codigo),
    })


def _nombre(anotacion: DictionaryObject) -> str | None:
    if "/T" in anotacion:
        return str(anotacion["/T"])
    padre = anotacion.get("/Parent")
    if padre is not None:
        padre = padre.get_object()
        if "/T" in padre:
            return str(padre["/T"])
    return None


def postprocesar(res: ResultadoMaquetacion, idioma: str = "es-ES") -> bytes:
    writer = PdfWriter(clone_from=PdfReader(io.BytesIO(res.pdf)))
    raiz = writer._root_object
    acroform = raiz["/AcroForm"].get_object() if "/AcroForm" in raiz else None
    if acroform is None:
        acroform = DictionaryObject({NameObject("/Fields"): ArrayObject()})
        raiz[NameObject("/AcroForm")] = writer._add_object(acroform)

    # 1) Acciones de validación / formato
    for pagina in writer.pages:
        for ref in pagina.get("/Annots", []) or []:
            anot = ref.get_object()
            nombre = _nombre(anot)
            acciones = res.acciones.get(nombre or "")
            if not acciones or "/T" not in anot:
                continue
            anot[NameObject("/AA")] = DictionaryObject(
                {NameObject(f"/{k}"): _accion_js(v) for k, v in acciones.items()})

    # 2) Campos de firma (/FT /Sig), compatibles con AutoFirma, Acrobat, etc.
    for firma in res.firmas:
        pagina = writer.pages[firma.pagina - 1]
        margen = 3
        x1, y1, x2, y2 = firma.rect
        campo = DictionaryObject({
            NameObject("/Type"): NameObject("/Annot"),
            NameObject("/Subtype"): NameObject("/Widget"),
            NameObject("/FT"): NameObject("/Sig"),
            NameObject("/T"): TextStringObject(firma.nombre),
            NameObject("/TU"): TextStringObject("Firma del documento"),
            NameObject("/F"): NumberObject(4),
            NameObject("/Rect"): ArrayObject([FloatObject(x1 + margen), FloatObject(y1 + 12),
                                              FloatObject(x2 - margen), FloatObject(y2 - margen)]),
            NameObject("/P"): pagina.indirect_reference,
        })
        ref = writer._add_object(campo)
        if "/Annots" not in pagina:
            pagina[NameObject("/Annots")] = ArrayObject()
        pagina["/Annots"].append(ref)
        acroform["/Fields"].append(ref)

    # 3) Que el lector regenere apariencias (formato de fechas, importes...)
    acroform[NameObject("/NeedAppearances")] = BooleanObject(True)

    # 4) Idioma y preferencias de visualización (accesibilidad básica)
    raiz[NameObject("/Lang")] = TextStringObject(idioma)
    raiz[NameObject("/ViewerPreferences")] = DictionaryObject(
        {NameObject("/DisplayDocTitle"): BooleanObject(True)})

    salida = io.BytesIO()
    writer.write(salida)
    return salida.getvalue()
