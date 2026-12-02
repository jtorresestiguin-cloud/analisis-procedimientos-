"""Arranque: `analisis-procedimientos` o `python -m analisis`."""
from __future__ import annotations

import argparse


def main() -> None:
    import uvicorn

    p = argparse.ArgumentParser(description="Servidor de la aplicación de análisis de procedimientos")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--puerto", type=int, default=8000)
    p.add_argument("--recarga", action="store_true", help="Recargar al cambiar el código (desarrollo)")
    a = p.parse_args()
    uvicorn.run("analisis.app:crear_app", factory=True, host=a.host, port=a.puerto, reload=a.recarga)


if __name__ == "__main__":
    main()
