"""Catálogos de referencia y plantillas de procedimiento.

Los valores económicos y de tiempos son orientativos y ficticios: cada órgano los ajusta.
"""
from __future__ import annotations

import copy

from .esquemas import ConfigProcedimiento

GRUPOS = [
    {"id": "AC", "nombre": "Alto cargo / órgano directivo", "coste_anual": 75000},
    {"id": "A1", "nombre": "Subgrupo A1 · técnico superior", "coste_anual": 52000},
    {"id": "A2", "nombre": "Subgrupo A2 · técnico de gestión", "coste_anual": 43000},
    {"id": "C1", "nombre": "Subgrupo C1 · administrativo", "coste_anual": 35000},
    {"id": "C2", "nombre": "Subgrupo C2 · auxiliar administrativo", "coste_anual": 30000},
    {"id": "AP", "nombre": "Agrupaciones profesionales (E)", "coste_anual": 26000},
    {"id": "LAB", "nombre": "Personal laboral", "coste_anual": 32000},
]

# Fases habituales del procedimiento administrativo común (Ley 39/2015 y Ley 40/2015).
FASES = [
    {"id": "registro", "nombre": "Registro de solicitudes", "etapa": "Iniciación", "base_legal": "Arts. 16 y 66 LPAC",
     "minutos": 5, "personal": [{"grupo": "C2", "personas": 2}], "dedicacion": 50},
    {"id": "revision", "nombre": "Revisión y admisión", "etapa": "Iniciación", "base_legal": "Art. 68 LPAC",
     "minutos": 20, "personal": [{"grupo": "C1", "personas": 2}], "dedicacion": 60,
     "subsanacion": {"pct": 30, "plazo": 10}},
    {"id": "informes", "nombre": "Petición de informes", "etapa": "Instrucción", "base_legal": "Arts. 79 y 80 LPAC",
     "minutos": 10, "personal": [{"grupo": "A2", "personas": 1}], "dedicacion": 40, "espera": 10},
    {"id": "valoracion", "nombre": "Valoración técnica", "etapa": "Instrucción", "base_legal": "Art. 75 LPAC",
     "minutos": 60, "personal": [{"grupo": "A1", "personas": 1}, {"grupo": "A2", "personas": 2}], "dedicacion": 75},
    {"id": "comision", "nombre": "Comisión de valoración", "etapa": "Instrucción", "base_legal": "Arts. 15 a 18 LRJSP",
     "minutos": 5, "personal": [{"grupo": "A1", "personas": 3}], "dedicacion": 10, "espera": 7},
    {"id": "audiencia", "nombre": "Trámite de audiencia", "etapa": "Instrucción", "base_legal": "Art. 82 LPAC",
     "minutos": 15, "personal": [{"grupo": "A2", "personas": 1}], "dedicacion": 30, "espera": 10},
    {"id": "infopub", "nombre": "Información pública", "etapa": "Instrucción", "base_legal": "Art. 83 LPAC",
     "minutos": 10, "personal": [{"grupo": "C1", "personas": 1}], "dedicacion": 20, "espera": 20},
    {"id": "propuesta", "nombre": "Propuesta de resolución", "etapa": "Finalización", "base_legal": "Art. 88 LPAC",
     "minutos": 20, "personal": [{"grupo": "A1", "personas": 1}, {"grupo": "A2", "personas": 1}], "dedicacion": 60},
    {"id": "fiscal", "nombre": "Fiscalización previa", "etapa": "Finalización", "base_legal": "Control interno del gasto",
     "minutos": 15, "personal": [{"grupo": "A1", "personas": 1}], "dedicacion": 30, "espera": 5},
    {"id": "firma", "nombre": "Firma de la resolución", "etapa": "Finalización", "base_legal": "Arts. 21 y 88 LPAC",
     "minutos": 3, "personal": [{"grupo": "AC", "personas": 1}], "dedicacion": 20},
    {"id": "publicacion", "nombre": "Publicación en diario oficial", "etapa": "Finalización", "base_legal": "Art. 45 LPAC",
     "minutos": 5, "personal": [{"grupo": "C1", "personas": 1}], "dedicacion": 20, "espera": 5},
    {"id": "notificacion", "nombre": "Notificación", "etapa": "Finalización", "base_legal": "Arts. 40 a 43 LPAC",
     "minutos": 5, "personal": [{"grupo": "C2", "personas": 2}], "dedicacion": 40, "espera": 5},
    {"id": "recurso", "nombre": "Resolución de recursos", "etapa": "Revisión", "base_legal": "Arts. 112 a 124 LPAC",
     "minutos": 90, "personal": [{"grupo": "A1", "personas": 1}], "dedicacion": 20, "pct_aplica": 8},
]
ACTIVAS_POR_DEFECTO = {"registro", "revision", "valoracion", "propuesta", "firma", "notificacion"}

# Tabla A del Método de Costes Estándar (Manual de simplificación administrativa y reducción de cargas).
TIPOS_CARGA = [
    (1, "Presentar una solicitud presencialmente", 80), (2, "Presentar una solicitud electrónica", 5),
    (3, "Tramitación mediante intermediarios", 35), (4, "Presentación convencional de documentos, facturas o requisitos", 5),
    (5, "Presentación de una comunicación presencialmente", 30), (6, "Presentación de una comunicación electrónicamente", 2),
    (7, "Presentación electrónica de documentos, facturas o requisitos", 4), (8, "Aportación de datos", 2),
    (9, "Presentación de copias compulsadas", 1), (10, "Presentación de un informe o memoria", 500),
    (11, "Obligación de conservar documentos", 20), (12, "Inscripción convencional en un registro", 110),
    (13, "Inscripción electrónica en un registro", 50), (14, "Llevanza de libros", 300),
    (15, "Llevanza de libros en vía electrónica", 150), (16, "Auditoría o controles por profesionales externos", 1500),
    (17, "Información a terceros", 100), (18, "Formalización en documentos públicos", 500),
    (19, "Obligación de comunicar o publicar información", 100),
]

MEDIDAS = [
    {"id": "rpa-registro", "tipo": "automatizacion", "nombre": "RPA de registro", "fase": "registro",
     "parametro": "minutos", "modo": "valor", "valor": 1, "inversion": 18000, "mantenimiento": 3000,
     "descripcion": "Automatiza el alta y la clasificación inicial del expediente."},
    {"id": "validacion", "tipo": "automatizacion", "nombre": "Validación automática de documentación", "fase": "revision",
     "parametro": "subsanacion", "modo": "valor", "valor": 15, "inversion": 25000, "mantenimiento": 4000,
     "descripcion": "Comprobaciones en el formulario que evitan solicitudes incompletas."},
    {"id": "informes-electronicos", "tipo": "automatizacion", "nombre": "Petición electrónica de informes", "fase": "informes",
     "parametro": "espera", "modo": "valor", "valor": 4, "inversion": 15000, "mantenimiento": 2500,
     "descripcion": "Solicitud y recepción de informes entre órganos por medios electrónicos."},
    {"id": "ia-valoracion", "tipo": "automatizacion", "nombre": "Asistente IA para la valoración", "fase": "valoracion",
     "parametro": "minutos", "modo": "porcentaje", "valor": 30, "inversion": 60000, "mantenimiento": 12000,
     "descripcion": "Apoya al personal técnico; la decisión sigue siendo humana."},
    {"id": "borradores", "tipo": "automatizacion", "nombre": "Borradores automáticos de propuesta", "fase": "propuesta",
     "parametro": "minutos", "modo": "porcentaje", "valor": 60, "inversion": 20000, "mantenimiento": 3000,
     "descripcion": "Genera el borrador de propuesta a partir de la valoración."},
    {"id": "firma-lotes", "tipo": "automatizacion", "nombre": "Firma por lotes", "fase": "firma",
     "parametro": "minutos", "modo": "valor", "valor": 1, "inversion": 8000, "mantenimiento": 1000,
     "descripcion": "El órgano firma bloques de resoluciones."},
    {"id": "notificacion-auto", "tipo": "automatizacion", "nombre": "Notificación automatizada", "fase": "notificacion",
     "parametro": "minutos", "modo": "valor", "valor": 1, "inversion": 12000, "mantenimiento": 2000,
     "descripcion": "Puesta a disposición y envío automáticos de la notificación."},
    {"id": "art28", "tipo": "simplificacion", "nombre": "No exigir documentos que ya obran en la Administración",
     "fase": "revision", "parametro": "subsanacion", "modo": "porcentaje", "valor": 25, "inversion": 30000,
     "mantenimiento": 5000, "ahorro_cargas": 8, "descripcion": "Consulta de certificados por interoperabilidad (art. 28 LPAC)."},
    {"id": "ayuda-cumplimentacion", "tipo": "simplificacion", "nombre": "Ayuda guiada a la cumplimentación",
     "fase": "revision", "parametro": "subsanacion", "modo": "porcentaje", "valor": 30, "inversion": 20000,
     "mantenimiento": 3000, "ahorro_cargas": 30, "descripcion": "Formulario guiado con validaciones."},
]


def tipos_carga() -> list[dict]:
    return [{"n": n, "descripcion": d, "coste_unitario": c} for n, d, c in TIPOS_CARGA]


def fase_catalogo(fid: str) -> dict:
    for f in FASES:
        if f["id"] == fid:
            return copy.deepcopy(f)
    raise KeyError(fid)


def plantilla_basica(nombre: str) -> ConfigProcedimiento:
    fases = []
    for f in FASES:
        f = copy.deepcopy(f)
        f["activa"] = f["id"] in ACTIVAS_POR_DEFECTO
        fases.append(f)
    fases_activas = {f["id"] for f in fases}
    return ConfigProcedimiento.model_validate({
        "general": {"nombre": nombre},
        "grupos": copy.deepcopy(GRUPOS),
        "fases": fases,
        "tipos_carga": tipos_carga(),
        "cargas": [
            {"id": "solicitud", "documento": "Solicitud electrónica", "fase": "registro", "tipo": 2, "cantidad": 1},
        ],
        "medidas": [m for m in copy.deepcopy(MEDIDAS) if m["fase"] in fases_activas],
    })


def plantilla_ejemplo(nombre: str) -> ConfigProcedimiento:
    """Caso ficticio de ayudas al alquiler, el mismo de la maqueta."""
    cfg = plantilla_basica(nombre).model_dump()
    cfg["general"].update({
        "organo": "Dirección General de Vivienda", "sia": "2045871", "plazo": 3, "unidad_plazo": "meses",
        "solicitudes_anuales": 4900, "perfil_mensual": [0.6, 0.8, 1.6, 1.7, 1.1, 0.9, 0.6, 0.5, 1.0, 1.1, 1.0, 0.9],
    })
    ajustes = {
        "registro": {"minutos": 6}, "revision": {"personal": [{"grupo": "C1", "personas": 3}]},
        "informes": {"activa": True, "minutos": 8, "dedicacion": 50, "espera": 15},
        "valoracion": {"minutos": 55, "pendientes_iniciales": 180},
        "comision": {"activa": True, "minutos": 4},
    }
    for f in cfg["fases"]:
        f.update(ajustes.get(f["id"], {}))
    activas = {f["id"] for f in cfg["fases"]}
    cfg["medidas"] = [m for m in copy.deepcopy(MEDIDAS) if m["fase"] in activas]
    cfg["cargas"] = [
        {"id": "solicitud-e", "documento": "Solicitud electrónica", "fase": "registro", "tipo": 2, "cantidad": 0.7},
        {"id": "solicitud-p", "documento": "Solicitud presencial", "fase": "registro", "tipo": 1, "cantidad": 0.3},
        {"id": "contrato", "documento": "Contrato de arrendamiento", "fase": "registro", "tipo": 7, "cantidad": 1},
        {"id": "certificados", "documento": "Certificados AEAT y TGSS", "fase": "registro", "tipo": 7, "cantidad": 2},
        {"id": "cuenta", "documento": "Datos de la cuenta bancaria", "fase": "registro", "tipo": 8, "cantidad": 1},
    ]
    cfg["reglas"] = [
        {"id": "informe-desfavorable", "fase": "informes", "condicion": "Informe desfavorable de los servicios sociales",
         "pct": 5, "accion": "archivo"},
        {"id": "residencia", "fase": "valoracion", "condicion": "Falta acreditar la residencia habitual",
         "pct": 8, "accion": "volver", "destino": "revision"},
    ]
    return ConfigProcedimiento.model_validate(cfg)


PLANTILLAS = {"basica": plantilla_basica, "ejemplo": plantilla_ejemplo}
