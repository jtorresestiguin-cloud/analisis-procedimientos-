# Análisis de procedimientos

Aplicación web para configurar un procedimiento administrativo, cargar sus datos reales,
diagnosticar cómo funciona y simular cambios («qué pasaría si…»).

| Paso | Estado |
|---|---|
| 1. Procedimiento (configuración) | Disponible |
| 2. Datos (importación CSV/Excel y entrada manual) | Próxima entrega |
| 3. Diagnóstico | Próxima entrega |
| 4. Simulación | Pendiente (motor de simulación) |

La maqueta navegable de las cuatro pantallas está en [`docs/maqueta/index.html`](maqueta/index.html).

## Estructura

- `servidor/`: API en Python (FastAPI, SQLAlchemy, Pydantic). Paquete `analisis`.
  - `esquemas.py`: modelo de la configuración y sus validaciones (mensajes en español).
  - `catalogo.py`: fases habituales de la LPAC, grupos de personal, tabla A del Método de Costes Estándar, medidas y plantillas.
  - `calculos.py`: plazo en días hábiles, costes, capacidad por fase y cargas administrativas.
  - `api.py`: rutas REST bajo `/api`.
- `web/`: interfaz en React y TypeScript (Vite).

La configuración de cada procedimiento se guarda como un documento JSON validado. Cada guardado
incrementa una versión: si dos personas editan a la vez, la segunda recibe un aviso en lugar de
sobrescribir los cambios de la primera.

## Puesta en marcha

```bash
# Servidor
cd servidor
python -m venv .venv && .venv/bin/pip install -e '.[dev]'
.venv/bin/pytest                       # pruebas
.venv/bin/analisis-procedimientos      # http://127.0.0.1:8000 (API y web compilada)

# Interfaz
cd web
npm install
npm run build      # genera web/dist, que sirve el servidor
npm run dev        # desarrollo con recarga en http://localhost:5173 (redirige /api al puerto 8000)
```

Variables de entorno:

- `ANALISIS_DB_URL`: base de datos (por defecto SQLite en `datos/analisis.db`; en producción, PostgreSQL:
  `postgresql+psycopg://usuario:clave@servidor/analisis`, instalando antes `psycopg`).
- `ANALISIS_DATOS`: carpeta del fichero SQLite por defecto.
- `ANALISIS_WEB`: carpeta de la interfaz compilada (por defecto `web/dist`).

## API

| Método | Ruta | Uso |
|---|---|---|
| GET | `/api/catalogo` | Fases, grupos, tipos de carga y medidas de referencia |
| GET | `/api/procedimientos?q=` | Lista, con búsqueda por nombre o código SIA |
| POST | `/api/procedimientos` | Crea a partir de la plantilla `basica` o `ejemplo` |
| GET / PUT / DELETE | `/api/procedimientos/{id}` | Lee, guarda (con `version`) o borra |
| POST | `/api/procedimientos/{id}/duplicar` | Duplica |
| GET | `/api/procedimientos/{id}/resumen` | Plazo, costes, capacidad por fase y cargas |

La documentación interactiva está en `/docs` con el servidor en marcha.

## Versión publicada (GitHub Pages)

GitHub Pages solo sirve ficheros estáticos, así que la versión publicada no usa el servidor:
ejecuta en el navegador, con [Pyodide](https://pyodide.org), los mismos módulos Python de
validación, catálogo y cálculos (`esquemas.py`, `catalogo.py`, `calculos.py`, `errores.py`).
Las rutas de la API se reproducen en `web/src/navegador/api_navegador.py`, y una prueba
(`servidor/tests/test_api_navegador.py`) comprueba que responden igual que el servidor.

- Los procedimientos se guardan solo en el navegador de cada persona (almacenamiento local).
- La primera carga descarga Pyodide (unos segundos); después queda en la caché del navegador.
- `npm run build:navegador` genera la versión en `web/dist-pages`.
- El flujo `.github/workflows/pages.yml` pasa las pruebas, construye la web, añade la maqueta en
  `/maqueta/` y la despliega en cada envío a la rama de desarrollo.
