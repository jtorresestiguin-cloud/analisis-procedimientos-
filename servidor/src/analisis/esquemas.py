"""Esquema de la configuración de un procedimiento administrativo.

La configuración completa se guarda como un documento JSON validado por estos modelos.
Los nombres de los campos están en español porque son los que ve y edita el personal técnico.
"""
from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Etapa = Literal["Iniciación", "Instrucción", "Finalización", "Revisión"]
ETAPAS: tuple[str, ...] = ("Iniciación", "Instrucción", "Finalización", "Revisión")

ID = Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,39}$", description="Identificador interno: minúsculas, números, guiones")


class Modelo(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class DatosGenerales(Modelo):
    nombre: str = Field(min_length=1, max_length=300)
    organo: str = Field(default="", max_length=300)
    sia: str = Field(default="", pattern=r"^\d{0,9}$", description="Código del Sistema de Información Administrativa")
    plazo: int = Field(default=3, ge=1, le=3650, description="Plazo máximo para resolver y notificar (art. 21 LPAC)")
    unidad_plazo: Literal["meses", "habiles", "naturales"] = "meses"
    computo: Literal["solicitud", "oficio"] = "solicitud"
    silencio: Literal["estimatorio", "desestimatorio"] = "desestimatorio"
    suspender_subsanacion: bool = Field(default=False, description="Art. 22.1.a LPAC")
    solicitudes_anuales: int = Field(default=1000, ge=0, le=10_000_000)
    perfil_mensual: list[float] = Field(default_factory=lambda: [1.0] * 12, description="Peso relativo de cada mes")
    dias_habiles_anuales: int = Field(default=250, ge=1, le=366)
    jornada_minutos: int = Field(default=420, ge=1, le=1440, description="Minutos de trabajo efectivo al día")
    horas_anuales: int = Field(default=1540, ge=1, le=4000, description="Horas efectivas al año por persona")

    @field_validator("perfil_mensual")
    @classmethod
    def _doce_meses(cls, v: list[float]) -> list[float]:
        if len(v) != 12:
            raise ValueError("Debe tener un valor por cada uno de los 12 meses")
        if any(x < 0 for x in v):
            raise ValueError("Los pesos mensuales no pueden ser negativos")
        if sum(v) == 0:
            raise ValueError("Al menos un mes debe tener solicitudes")
        return v


class Grupo(Modelo):
    id: str = Field(pattern=r"^[A-Z0-9]{1,6}$")
    nombre: str = Field(min_length=1, max_length=120)
    coste_anual: float = Field(ge=0, le=1_000_000)


class Asignacion(Modelo):
    grupo: str
    personas: int = Field(ge=0, le=999)


class Subsanacion(Modelo):
    pct: float = Field(ge=0, le=100, description="% de solicitudes que hay que subsanar")
    plazo: float = Field(default=10, ge=0, le=365, description="Días hábiles que tiene el interesado (art. 68 LPAC)")


class Fase(Modelo):
    id: str = ID
    nombre: str = Field(min_length=1, max_length=160)
    etapa: Etapa
    base_legal: str = Field(default="", max_length=200)
    activa: bool = True
    minutos: float = Field(ge=0, le=100_000, description="Minutos de trabajo por expediente")
    personal: list[Asignacion] = Field(default_factory=list)
    dedicacion: float = Field(default=100, ge=0, le=100, description="% de la jornada dedicado a este procedimiento")
    espera: float = Field(default=0, ge=0, le=3650, description="Días hábiles de espera ajena a la unidad")
    pct_aplica: float = Field(default=100, ge=0, le=100, description="% de expedientes que pasan por la fase")
    subsanacion: Subsanacion | None = None
    pendientes_iniciales: int = Field(default=0, ge=0, le=10_000_000)


ACCIONES = ("archivo", "desistimiento", "denegacion", "volver", "saltar", "activar")
ACCIONES_CON_DESTINO = {"volver", "saltar", "activar"}


class Regla(Modelo):
    id: str = ID
    fase: str
    condicion: str = Field(min_length=1, max_length=300)
    pct: float = Field(ge=0, le=100)
    accion: Literal["archivo", "desistimiento", "denegacion", "volver", "saltar", "activar"]
    destino: str | None = None
    activa: bool = True

    @model_validator(mode="after")
    def _destino(self) -> Regla:
        if self.accion in ACCIONES_CON_DESTINO and not self.destino:
            raise ValueError("Esta acción necesita una fase de destino")
        if self.accion not in ACCIONES_CON_DESTINO:
            self.destino = None
        return self


class TipoCarga(Modelo):
    n: int = Field(ge=1, le=999)
    descripcion: str = Field(min_length=1, max_length=200)
    coste_unitario: float = Field(ge=0, le=1_000_000)


class Carga(Modelo):
    id: str = ID
    documento: str = Field(min_length=1, max_length=200)
    fase: str
    tipo: int
    cantidad: float = Field(default=1, ge=0, le=1000, description="Cantidad media por expediente (0,3 = 30 %)")


class Medida(Modelo):
    id: str = ID
    tipo: Literal["automatizacion", "simplificacion"]
    nombre: str = Field(min_length=1, max_length=200)
    descripcion: str = Field(default="", max_length=1000)
    fase: str
    parametro: Literal["minutos", "subsanacion", "espera"]
    modo: Literal["porcentaje", "valor"]
    valor: float = Field(ge=0, le=100_000)
    inversion: float = Field(default=0, ge=0, le=1e9)
    mantenimiento: float = Field(default=0, ge=0, le=1e9)
    ahorro_cargas: float = Field(default=0, ge=0, le=1e6, description="€ que ahorra cada solicitante")

    @model_validator(mode="after")
    def _rangos(self) -> Medida:
        if self.modo == "porcentaje" and self.valor > 100:
            raise ValueError("Una reducción no puede superar el 100 %")
        if self.parametro == "subsanacion" and self.valor > 100:
            raise ValueError("El % de subsanación no puede superar 100")
        return self


def _repetidos(valores: list[str]) -> list[str]:
    vistos, rep = set(), []
    for v in valores:
        if v in vistos and v not in rep:
            rep.append(v)
        vistos.add(v)
    return rep


class ConfigProcedimiento(Modelo):
    """Documento completo con la configuración de un procedimiento."""

    general: DatosGenerales
    grupos: list[Grupo]
    fases: list[Fase]
    reglas: list[Regla] = Field(default_factory=list)
    tipos_carga: list[TipoCarga]
    cargas: list[Carga] = Field(default_factory=list)
    medidas: list[Medida] = Field(default_factory=list)

    @model_validator(mode="after")
    def _coherencia(self) -> ConfigProcedimiento:
        errores: list[str] = []
        for nombre, lista in (("grupos", [g.id for g in self.grupos]), ("fases", [f.id for f in self.fases]),
                              ("reglas", [r.id for r in self.reglas]), ("cargas", [c.id for c in self.cargas]),
                              ("medidas", [m.id for m in self.medidas]), ("tipos de carga", [str(t.n) for t in self.tipos_carga])):
            if rep := _repetidos(lista):
                errores.append(f"Identificadores repetidos en {nombre}: {', '.join(rep)}")
        grupos = {g.id for g in self.grupos}
        fases = {f.id: f for f in self.fases}
        tipos = {t.n for t in self.tipos_carga}
        if not any(f.activa for f in self.fases):
            errores.append("El procedimiento necesita al menos una fase activa")
        for f in self.fases:
            for a in f.personal:
                if a.grupo not in grupos:
                    errores.append(f"La fase «{f.nombre}» usa el grupo {a.grupo}, que no existe")
        for r in self.reglas:
            if r.fase not in fases:
                errores.append(f"La regla «{r.condicion}» se refiere a una fase que no existe")
            if r.destino and r.destino not in fases:
                errores.append(f"La regla «{r.condicion}» tiene una fase de destino que no existe")
        for c in self.cargas:
            if c.fase not in fases:
                errores.append(f"El documento «{c.documento}» se asigna a una fase que no existe")
            if c.tipo not in tipos:
                errores.append(f"El documento «{c.documento}» usa un tipo de carga que no existe")
        for m in self.medidas:
            if m.fase not in fases:
                errores.append(f"La medida «{m.nombre}» se aplica a una fase que no existe")
            elif m.parametro == "subsanacion" and fases[m.fase].subsanacion is None:
                errores.append(f"La medida «{m.nombre}» reduce la subsanación, pero la fase «{fases[m.fase].nombre}» no tiene subsanación")
        if errores:
            raise ValueError("; ".join(errores))
        return self


# ---------- Peticiones y respuestas de la API ----------

class NuevoProcedimiento(Modelo):
    nombre: str = Field(min_length=1, max_length=300)
    plantilla: Literal["basica", "ejemplo"] = "basica"


class GuardarProcedimiento(Modelo):
    version: int = Field(ge=1, description="Versión que se editó; evita sobrescribir cambios ajenos")
    config: ConfigProcedimiento


class ProcedimientoResumen(BaseModel):
    id: int
    nombre: str
    organo: str
    sia: str
    fases_activas: int
    actualizado: datetime


class ProcedimientoCompleto(BaseModel):
    id: int
    version: int
    creado: datetime
    actualizado: datetime
    config: ConfigProcedimiento
