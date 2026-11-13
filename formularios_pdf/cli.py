"""Interfaz de línea de órdenes: ``formularios-pdf`` / ``python -m formularios_pdf``."""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path

from . import __version__, generar
from .modelo import (ErrorDefinicion, cargar, listar_bloques, listar_procedimientos,
                     ruta_procedimiento, cargar_bloque)


def _secciones(con: list[str], sin: list[str]) -> dict[str, bool]:
    res = {s: True for s in con or []}
    res.update({s: False for s in sin or []})
    return res


def cmd_listar(args) -> int:
    print("Plantillas de procedimiento (formularios-pdf nuevo -p <clave>):")
    for clave, titulo in listar_procedimientos().items():
        print(f"  {clave:32} {titulo}")
    print("\nBloques reutilizables (secciones con 'incluir: <bloque>'):")
    for b in listar_bloques():
        print(f"  {b:32} {cargar_bloque(b).get('titulo', '')}")
    return 0


def cmd_nuevo(args) -> int:
    from . import asistente
    if args.por_defecto:
        datos = asistente.ejecutar(args.procedimiento, preguntar=lambda _: "", mostrar=lambda _: None)
    else:
        datos = asistente.ejecutar(args.procedimiento)
    destino = Path(args.salida or f"{args.procedimiento or 'formulario'}.yaml")
    asistente.guardar(datos, destino)
    print(f"\nConfiguración guardada en {destino}")
    if args.pdf or args.por_defecto:
        pdf = destino.with_suffix(".pdf")
        generar(destino, pdf)
        print(f"PDF generado en {pdf}")
    return 0


def cmd_generar(args) -> int:
    origen = Path(args.definicion)
    if not origen.exists() and not origen.suffix:
        origen = ruta_procedimiento(args.definicion)  # permite usar la clave de una plantilla
    form = cargar(origen, _secciones(args.con, args.sin))
    for aviso in form.avisos:
        print(f"Aviso: {aviso}", file=sys.stderr)
    destino = Path(args.salida or Path(origen.name).with_suffix(".pdf"))
    generar(form, destino)
    print(f"PDF generado en {destino} ({len(form.nombres_campos())} campos, "
          f"{len(form.secciones)} secciones)")
    return 0


def cmd_validar(args) -> int:
    form = cargar(args.definicion)
    print(f"✔ Definición válida: «{form.titulo}»")
    for n, sec in enumerate(form.secciones, start=1):
        marca = " (opcional)" if sec.opcional else ""
        print(f"  {n:2}. {sec.titulo}{marca}: {len(sec.campos)} campos")
    for aviso in form.avisos:
        print(f"  Aviso: {aviso}")
    return 0


def cmd_extraer(args) -> int:
    from .extraccion import extraer, validar_datos
    datos = extraer(args.pdf)
    if args.formato == "csv":
        w = csv.writer(sys.stdout)
        w.writerow(["campo", "valor"])
        for k, v in datos.items():
            w.writerow([k, v])
    else:
        print(json.dumps(datos, ensure_ascii=False, indent=2))
    if args.definicion:
        errores = validar_datos(cargar(args.definicion), datos)
        for e in errores:
            print(f"✘ {e}", file=sys.stderr)
        if errores:
            return 2
        print("✔ Datos conformes con la definición", file=sys.stderr)
    return 0


def construir_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="formularios-pdf",
        description="Generador de formularios PDF rellenables para las administraciones públicas.")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="orden", required=True)

    s = sub.add_parser("listar", help="Lista plantillas de procedimiento y bloques disponibles")
    s.set_defaults(func=cmd_listar)

    s = sub.add_parser("nuevo", help="Asistente para configurar un formulario según el procedimiento")
    s.add_argument("-p", "--procedimiento", help="Clave de la plantilla de procedimiento")
    s.add_argument("-o", "--salida", help="Fichero YAML de salida")
    s.add_argument("--pdf", action="store_true", help="Generar también el PDF")
    s.add_argument("--por-defecto", action="store_true",
                   help="No preguntar: usar los valores de la plantilla")
    s.set_defaults(func=cmd_nuevo)

    s = sub.add_parser("generar", help="Genera el PDF rellenable a partir de una definición YAML")
    s.add_argument("definicion", help="Fichero YAML o clave de una plantilla de procedimiento")
    s.add_argument("-o", "--salida", help="Fichero PDF de salida")
    s.add_argument("--con", action="append", metavar="SECCION", help="Incluir una sección opcional")
    s.add_argument("--sin", action="append", metavar="SECCION", help="Excluir una sección opcional")
    s.set_defaults(func=cmd_generar)

    s = sub.add_parser("validar", help="Comprueba una definición YAML sin generar el PDF")
    s.add_argument("definicion")
    s.set_defaults(func=cmd_validar)

    s = sub.add_parser("extraer", help="Extrae los datos de un PDF rellenado (JSON o CSV)")
    s.add_argument("pdf")
    s.add_argument("-d", "--definicion", help="Definición YAML para validar los datos extraídos")
    s.add_argument("-f", "--formato", choices=["json", "csv"], default="json")
    s.set_defaults(func=cmd_extraer)
    return p


def main(argv: list[str] | None = None) -> int:
    args = construir_parser().parse_args(argv)
    try:
        return args.func(args)
    except ErrorDefinicion as e:
        print(f"Error en la definición: {e}", file=sys.stderr)
        return 1
    except (KeyboardInterrupt, EOFError):
        print("\nCancelado.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
