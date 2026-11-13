"""formularios-pdf: generador de formularios PDF rellenables para las
administraciones públicas, organizados por secciones y configurables según
el procedimiento administrativo."""

from __future__ import annotations

from pathlib import Path

from .maquetador import maquetar
from .modelo import ErrorDefinicion, Formulario, cargar, desde_dict
from .postproceso import postprocesar

__version__ = "0.1.0"

__all__ = ["generar", "generar_bytes", "cargar", "desde_dict", "Formulario", "ErrorDefinicion"]


def generar_bytes(form: Formulario) -> bytes:
    """Devuelve el PDF rellenable del formulario como bytes."""
    return postprocesar(maquetar(form))


def generar(origen: str | Path | Formulario, destino: str | Path,
            incluir_opcionales: dict[str, bool] | None = None) -> Path:
    """Genera el PDF a partir de un YAML (o de un Formulario ya cargado)."""
    form = origen if isinstance(origen, Formulario) else cargar(origen, incluir_opcionales)
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(generar_bytes(form))
    return destino
