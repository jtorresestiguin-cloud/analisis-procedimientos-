# formularios-pdf

> Este repositorio contiene también la aplicación de **análisis de procedimientos**: ver [`docs/aplicacion.md`](docs/aplicacion.md).

Herramienta para crear **formularios PDF rellenables** destinados a las **administraciones públicas**,
organizados por **secciones** y configurables **según el procedimiento administrativo**.

Un formulario se describe en un fichero YAML, legible y versionable. La herramienta genera un PDF con
campos interactivos (AcroForm) que se puede rellenar con Adobe Acrobat/Reader, el navegador o
cualquier lector compatible, imprimir, firmar electrónicamente y presentar en registro.

## Características

- **Secciones numeradas** con cabecera, descripción y continuación automática entre páginas.
- **Bloques reutilizables** con las secciones habituales de la Ley 39/2015: persona solicitante,
  representante, medio de notificación, expone/solicita, documentación aportada, declaración
  responsable, consulta de datos (art. 28.2), datos bancarios, información RGPD, lugar, fecha y firma.
- **Plantillas de procedimiento** listas para adaptar: instancia general, solicitud de subvención,
  declaración responsable de obra menor y certificado de empadronamiento.
- **Asistente** (`formularios-pdf nuevo`) que configura el formulario para un procedimiento concreto:
  organismo, código DIR3, código SIA, secciones opcionales, documentación requerida…
- **Validación al rellenar** (JavaScript incrustado): NIF/NIE/CIF con letra de control, IBAN
  (módulo 97), correo electrónico, teléfono, código postal, fechas `dd/mm/aaaa` e importes `1.234,56 €`.
- **Campo de firma digital** real (`/Sig`), utilizable con AutoFirma, Acrobat y otras aplicaciones de firma.
- Cabecera institucional con escudo/logotipo, **recuadro para el sello de registro**, códigos del
  procedimiento, «Página X de Y» y pie con la normativa de aplicación.
- **Extracción de datos** de los PDF ya rellenados a JSON/CSV, con validación de obligatorios y formatos.

## Instalación

```bash
pip install -e .          # instala la orden «formularios-pdf»
# o sin instalar:  python -m formularios_pdf ...
```

Requiere Python ≥ 3.10, `reportlab`, `pypdf` y `PyYAML`.

## Uso rápido

```bash
# Ver plantillas de procedimiento y bloques disponibles
formularios-pdf listar

# Configurar un formulario para un procedimiento con el asistente (genera YAML + PDF)
formularios-pdf nuevo -p solicitud_subvencion -o mi_subvencion.yaml --pdf

# Generar el PDF a partir de un YAML (o directamente de una plantilla por su clave)
formularios-pdf generar mi_subvencion.yaml -o mi_subvencion.pdf
formularios-pdf generar instancia_general --sin representante

# Comprobar una definición
formularios-pdf validar mi_subvencion.yaml

# Extraer los datos de una solicitud ya rellenada y validarlos
formularios-pdf extraer solicitud_rellena.pdf -d mi_subvencion.yaml -f csv
```

En [`ejemplos/`](ejemplos/) hay PDF generados con cada plantilla y un formulario completo definido
desde cero ([`ayuda_alquiler_joven.yaml`](ejemplos/ayuda_alquiler_joven.yaml)).

## Definición de un formulario (YAML)

```yaml
formulario:
  titulo: Solicitud de ayuda al alquiler
  subtitulo: Convocatoria 2026
  version: "1.0"
  color: "#1F3A5F"              # color de las cabeceras
  registro: true                # recuadro para el sello de registro de entrada
  organismo:
    nombre: Ayuntamiento de Ejemplo
    unidad: Área de Vivienda
    dir3: L01000000
    escudo: escudo.png          # opcional
  procedimiento:
    nombre: Ayudas al alquiler
    codigo: VIV-01
    sia: "123456"
  proteccion_datos:             # alimenta el bloque «proteccion_datos»
    responsable: "{{organismo.nombre}}"
    finalidad: Gestión de las ayudas.
    legitimacion: Ejercicio de poderes públicos (art. 6.1.e RGPD).
    destinatarios: Base de Datos Nacional de Subvenciones.
    informacion_adicional: Consulte la sede electrónica.
  pie: Texto del pie de página (normativa, etc.)

secciones:
  - incluir: solicitante        # bloque estándar
  - incluir: representante
    incluida: false             # sección opcional desactivada
  - id: vivienda                # sección propia
    titulo: Datos de la vivienda
    descripcion: Texto explicativo bajo la cabecera.
    campos:
      - {id: direccion, etiqueta: Dirección, obligatorio: true, ancho: 9}
      - {id: cp, tipo: cp, etiqueta: Código postal, ancho: 3}
      - {id: renta, tipo: importe, etiqueta: Renta mensual, ancho: 6}
  - incluir: firma
```

### Secciones

| Clave | Descripción |
|---|---|
| `id`, `titulo` | Identificador (letras, números y `_`) y título de la sección. |
| `descripcion` | Texto en cursiva bajo la cabecera. |
| `campos` | Lista de campos. |
| `opcional`, `pregunta` | Sección opcional; el asistente formula la `pregunta` para incluirla o no. |
| `incluida` | `false` para excluir una sección opcional (también `--sin <id>` / `--con <id>`). |
| `salto_pagina` | Empieza la sección en una página nueva. |
| `mantener_junta` | No partir la sección entre páginas. |

Al **incluir un bloque** (`incluir: <bloque>`) se puede sobrescribir cualquier clave de la sección y además:

```yaml
  - incluir: solicitante
    titulo: Datos de la entidad
    omitir: [apellido1, apellido2]               # quitar campos
    modificar:                                   # ajustar campos existentes
      nif: {etiqueta: CIF}
    campos_adicionales:                          # añadir campos al final
      - {id: web, etiqueta: Página web}
```

### Campos

| Clave | Descripción |
|---|---|
| `id` | Identificador. El nombre del campo en el PDF es `<seccion>_<campo>`. |
| `tipo` | Ver tabla de tipos (por defecto `texto`). |
| `etiqueta`, `ayuda` | Rótulo visible y texto de ayuda (tooltip). |
| `obligatorio` | Marca con `*` y como obligatorio en el PDF. En `casillas`, exige marcar todas. |
| `ancho` | Columnas que ocupa en una rejilla de 12 (por defecto 12). |
| `nueva_fila` | Fuerza a empezar una nueva fila. |
| `valor` | Valor inicial. |
| `max` | Longitud máxima. |

| Tipo | Uso | Claves propias |
|---|---|---|
| `texto` | Texto de una línea | |
| `texto_largo` | Texto multilínea | `lineas` |
| `numero` | Número | `decimales` |
| `importe` | Importe en euros (`1.234,56 €`) | |
| `fecha` | Fecha `dd/mm/aaaa` | |
| `nif` | DNI, NIE o CIF validado | |
| `email`, `telefono`, `cp`, `iban` | Datos con validación de formato | |
| `casilla` | Una casilla de verificación | |
| `casillas` | Selección múltiple | `opciones`, `columnas_opciones` |
| `opciones` | Selección única (botones de opción) | `opciones`, `columnas_opciones` |
| `lista` | Desplegable | `opciones` |
| `tabla` | Tabla con filas rellenables | `columnas` (`etiqueta`, `ancho`, `tipo`), `filas` |
| `firma` | Campo de firma digital con recuadro | `alto` |
| `informativo` | Texto no rellenable (admite `<b>`, `<i>`, `<br/>`) | `texto` |
| `tabla_info` | Tabla informativa de dos columnas | `filas` (`titulo`, `texto`) |

Las `opciones` pueden ser textos o pares `{valor, etiqueta}`.

### Variables

Los textos admiten variables `{{...}}` tomadas de los metadatos del formulario, por ejemplo
`{{organismo.nombre}}`, `{{procedimiento.codigo}}` o `{{proteccion_datos.finalidad}}`.
`formularios-pdf validar` avisa de las variables que no estén definidas.

## Crear plantillas propias

- **Nuevo procedimiento**: añada un YAML en `formularios_pdf/plantillas/procedimientos/`;
  aparecerá en `listar` y en el asistente.
- **Nuevo bloque**: añada un YAML en `formularios_pdf/plantillas/bloques/` con `id`, `titulo` y
  `campos`; podrá usarse con `incluir: <nombre>`.

## Uso desde Python

```python
import formularios_pdf as fp

form = fp.cargar("mi_formulario.yaml", incluir_opcionales={"representante": False})
fp.generar(form, "salida.pdf")

from formularios_pdf.extraccion import extraer, validar_datos
datos = extraer("solicitud_rellena.pdf")
errores = validar_datos(form, datos)
```

## Pruebas

```bash
python -m unittest discover -s tests
```

## Limitaciones y posibles mejoras

- Las validaciones JavaScript se ejecutan en Acrobat/Reader y lectores compatibles; algunos visores
  (p. ej. navegadores) las ignoran. Por eso `extraer -d` repite las validaciones en el servidor.
- Aún no se generan PDF etiquetados (PDF/UA) ni PDF/A; se fija el idioma (`es-ES`) y el título.
- Ideas: mostrar/ocultar secciones según respuestas (p. ej. representante), editor visual web,
  exportación del esquema a JSON para integrarlo con la sede electrónica.
