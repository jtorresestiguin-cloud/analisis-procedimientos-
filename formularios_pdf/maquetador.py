"""Maquetación del formulario en PDF con campos rellenables (AcroForm).

La página se divide en una rejilla de 12 columnas. Cada campo ocupa
``ancho`` columnas; los campos se van colocando en filas y, cuando no caben
en la página, se pasa a la siguiente repitiendo la cabecera de la sección.
"""

from __future__ import annotations

import io
from dataclasses import dataclass, field, replace
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, Table, TableStyle

from .modelo import TIPOS_SIN_ETIQUETA_SUPERIOR, Campo, Formulario, Seccion, nombre_campo

# --- Medidas (puntos) -------------------------------------------------------
ANCHO_PAG, ALTO_PAG = A4
MARGEN = 40
MARGEN_SUP = 36
ALTO_PIE = 28
COLUMNAS = 12
HUECO = 6
ANCHO_UTIL = ANCHO_PAG - 2 * MARGEN
ANCHO_COL = (ANCHO_UTIL - (COLUMNAS - 1) * HUECO) / COLUMNAS

FUENTE = "Helvetica"
FUENTE_N = "Helvetica-Bold"
FUENTE_I = "Helvetica-Oblique"
TAM_ETIQ = 7.5
INTERLINEA_ETIQ = 9
ALTO_CAJA = 17
ALTO_LINEA_MULTI = 11
ALTO_OPCION = 13
TAM_CASILLA = 9
ALTO_CAB_SECCION = 17
SEP_FILAS = 6
SEP_SECCIONES = 10

GRIS_TEXTO = colors.HexColor("#333333")
GRIS_BORDE = colors.HexColor("#7A8794")
FONDO_CAMPO = colors.HexColor("#F4F7FB")
ROJO = colors.HexColor("#B00020")


@dataclass
class CampoFirma:
    nombre: str
    pagina: int
    rect: tuple[float, float, float, float]


@dataclass
class ResultadoMaquetacion:
    pdf: bytes
    paginas: int
    acciones: dict[str, dict[str, str]] = field(default_factory=dict)  # nombre -> {K,F,V}
    tipos: dict[str, str] = field(default_factory=dict)                 # nombre -> tipo
    firmas: list[CampoFirma] = field(default_factory=list)


def _estilo(nombre, **kw) -> ParagraphStyle:
    base = dict(fontName=FUENTE, fontSize=8, leading=10, textColor=GRIS_TEXTO, alignment=TA_LEFT)
    base.update(kw)
    return ParagraphStyle(nombre, **base)


ESTILO_INFO = _estilo("info", fontSize=7.8, leading=9.8)
ESTILO_TABLA = _estilo("tabla", fontSize=7.2, leading=8.8)
ESTILO_TABLA_N = _estilo("tablan", fontName=FUENTE_N, fontSize=7.2, leading=8.8)


def _escapar(texto: str) -> str:
    """Escapa texto para Paragraph, permitiendo <b>, <i>, <u> y <br/>."""
    t = texto.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    for etiqueta in ("b", "i", "u"):
        t = t.replace(f"&lt;{etiqueta}&gt;", f"<{etiqueta}>").replace(f"&lt;/{etiqueta}&gt;", f"</{etiqueta}>")
    t = t.replace("&lt;br/&gt;", "<br/>").replace("&lt;br&gt;", "<br/>")
    return t.replace("\n", "<br/>")


class Maquetador:
    def __init__(self, form: Formulario, total_paginas: int | None = None):
        self.form = form
        self.total = total_paginas
        self.color = colors.HexColor(form.color)
        self.res = ResultadoMaquetacion(pdf=b"", paginas=0)

    # ------------------------------------------------------------------ API
    def maquetar(self) -> ResultadoMaquetacion:
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        c.setTitle(self.form.titulo)
        c.setSubject(self.form.procedimiento.get("nombre", self.form.subtitulo))
        c.setAuthor(self.form.organismo.get("nombre", ""))
        c.setCreator("formularios-pdf")
        self.c = c
        self.pagina = 1
        self.y = self._cabecera_primera()

        for n, sec in enumerate(self.form.secciones, start=1):
            self._seccion(n, sec)

        self._pie()
        c.showPage()
        c.save()
        self.res.pdf = buf.getvalue()
        self.res.paginas = self.pagina
        return self.res

    # ------------------------------------------------------------ páginas
    def _limite_inferior(self) -> float:
        return MARGEN + ALTO_PIE

    def _nueva_pagina(self):
        self._pie()
        self.c.showPage()
        self.pagina += 1
        self.y = self._cabecera_continuacion()

    def _cabecera_primera(self) -> float:
        c, f = self.c, self.form
        top = ALTO_PAG - MARGEN_SUP
        org = f.organismo
        x = MARGEN
        alto_bloque = 70 if f.registro else 46

        escudo = org.get("escudo")
        if escudo and Path(escudo).exists():
            img = ImageReader(str(escudo))
            iw, ih = img.getSize()
            h = 46
            w = iw * h / ih
            c.drawImage(img, x, top - h, w, h, mask="auto")
            x += w + 8

        ancho_texto = (ANCHO_PAG - MARGEN - (190 if f.registro else 0)) - x
        c.setFillColor(self.color)
        yy = top - 11
        for linea in simpleSplit(org.get("nombre", ""), FUENTE_N, 11, ancho_texto):
            c.setFont(FUENTE_N, 11)
            c.drawString(x, yy, linea)
            yy -= 13
        c.setFillColor(GRIS_TEXTO)
        for clave in ("unidad", "direccion"):
            if org.get(clave):
                for linea in simpleSplit(str(org[clave]), FUENTE, 8, ancho_texto):
                    c.setFont(FUENTE, 8)
                    c.drawString(x, yy, linea)
                    yy -= 10

        if f.registro:
            w, h = 180, alto_bloque
            rx, ry = ANCHO_PAG - MARGEN - w, top - h
            c.setStrokeColor(GRIS_BORDE)
            c.setDash(3, 2)
            c.setLineWidth(0.6)
            c.rect(rx, ry, w, h)
            c.setDash()
            c.setFont(FUENTE_I, 6.5)
            c.setFillColor(GRIS_BORDE)
            c.drawCentredString(rx + w / 2, ry + h - 9, "Espacio reservado para el registro de entrada")

        y = min(yy, top - alto_bloque) - 14

        # Banda del título
        lineas_tit = simpleSplit(f.titulo.upper(), FUENTE_N, 12.5, ANCHO_UTIL - 16)
        lineas_sub = simpleSplit(f.subtitulo, FUENTE, 8.5, ANCHO_UTIL - 16) if f.subtitulo else []
        h = 10 + 15 * len(lineas_tit) + 11 * len(lineas_sub)
        c.setFillColor(self.color)
        c.rect(MARGEN, y - h, ANCHO_UTIL, h, stroke=0, fill=1)
        c.setFillColor(colors.white)
        ty = y - 17
        for linea in lineas_tit:
            c.setFont(FUENTE_N, 12.5)
            c.drawString(MARGEN + 8, ty, linea)
            ty -= 15
        for linea in lineas_sub:
            c.setFont(FUENTE, 8.5)
            c.drawString(MARGEN + 8, ty + 3, linea)
            ty -= 11
        y -= h

        # Códigos del procedimiento
        p = f.procedimiento
        datos = [("Procedimiento", p.get("nombre")), ("Código", p.get("codigo")),
                 ("Código SIA", p.get("sia")), ("Órgano destinatario (DIR3)", org.get("dir3"))]
        datos = [(k, str(v)) for k, v in datos if v]
        if datos:
            texto = "   ·   ".join(f"<b>{_escapar(k)}:</b> {_escapar(v)}" for k, v in datos)
            par = Paragraph(texto, _estilo("cod", fontSize=7.3, leading=9))
            _, ph = par.wrap(ANCHO_UTIL - 12, 200)
            c.setFillColor(colors.HexColor("#E8EDF3"))
            c.rect(MARGEN, y - ph - 8, ANCHO_UTIL, ph + 8, stroke=0, fill=1)
            par.drawOn(c, MARGEN + 6, y - ph - 4)
            y -= ph + 8

        c.setFont(FUENTE_I, 6.8)
        c.setFillColor(GRIS_BORDE)
        c.drawRightString(ANCHO_PAG - MARGEN, y - 9, "Los campos marcados con * son obligatorios")
        return y - 16

    def _cabecera_continuacion(self) -> float:
        c = self.c
        top = ALTO_PAG - MARGEN_SUP
        c.setFont(FUENTE_N, 8)
        c.setFillColor(self.color)
        c.drawString(MARGEN, top - 8, self.form.organismo.get("nombre", ""))
        c.setFont(FUENTE, 7.5)
        c.setFillColor(GRIS_TEXTO)
        tit = simpleSplit(self.form.titulo, FUENTE, 7.5, ANCHO_UTIL * 0.6)[0]
        c.drawRightString(ANCHO_PAG - MARGEN, top - 8, tit)
        c.setStrokeColor(self.color)
        c.setLineWidth(0.8)
        c.line(MARGEN, top - 13, ANCHO_PAG - MARGEN, top - 13)
        return top - 26

    def _pie(self):
        c, f = self.c, self.form
        y = MARGEN
        c.setStrokeColor(GRIS_BORDE)
        c.setLineWidth(0.4)
        c.line(MARGEN, y + 14, ANCHO_PAG - MARGEN, y + 14)
        c.setFont(FUENTE, 6.5)
        c.setFillColor(GRIS_BORDE)
        izq = f.pie or ""
        ident = " · ".join(x for x in (f.procedimiento.get("codigo"), f.version and f"v{f.version}") if x)
        if ident:
            izq = f"{ident} · {izq}" if izq else ident
        for i, linea in enumerate(simpleSplit(izq, FUENTE, 6.5, ANCHO_UTIL - 80)[:2]):
            c.drawString(MARGEN, y + 5 - i * 8, linea)
        total = f" de {self.total}" if self.total else ""
        c.drawRightString(ANCHO_PAG - MARGEN, y + 5, f"Página {self.pagina}{total}")

    # ----------------------------------------------------------- secciones
    def _cabecera_seccion(self, n: int, sec: Seccion, continuacion=False):
        c = self.c
        c.setFillColor(self.color)
        c.rect(MARGEN, self.y - ALTO_CAB_SECCION, ANCHO_UTIL, ALTO_CAB_SECCION, stroke=0, fill=1)
        c.setFillColor(colors.white)
        c.setFont(FUENTE_N, 9)
        titulo = f"{n}. {sec.titulo.upper()}" + (" (continuación)" if continuacion else "")
        c.drawString(MARGEN + 6, self.y - 12, titulo)
        if sec.opcional and not continuacion:
            c.setFont(FUENTE_I, 7)
            c.drawRightString(ANCHO_PAG - MARGEN - 6, self.y - 12, "(cumplimentar solo si procede)")
        self.y -= ALTO_CAB_SECCION + 5

    def _alto_descripcion(self, sec: Seccion) -> tuple[Paragraph | None, float]:
        if not sec.descripcion:
            return None, 0
        par = Paragraph(_escapar(sec.descripcion), _estilo("desc", fontName=FUENTE_I, fontSize=7.5, leading=9))
        _, h = par.wrap(ANCHO_UTIL, 500)
        return par, h + 4

    def _seccion(self, n: int, sec: Seccion):
        if sec.salto_pagina and self.y < ALTO_PAG - 150:
            self._nueva_pagina()
        filas = self._agrupar_filas(sec.campos)
        par_desc, alto_desc = self._alto_descripcion(sec)
        alto_primera = self._alto_fila(filas[0]) if filas else 0
        if sec.mantener_junta:
            # Toda la sección en la misma página (si cabe en una página completa)
            alto_primera = sum(self._alto_fila(f) + SEP_FILAS for f in filas)
        if self.y - (ALTO_CAB_SECCION + 5 + alto_desc + alto_primera) < self._limite_inferior():
            self._nueva_pagina()
        self._cabecera_seccion(n, sec)
        if par_desc:
            par_desc.drawOn(self.c, MARGEN, self.y - alto_desc + 4)
            self.y -= alto_desc

        for fila in filas:
            alto = self._alto_fila(fila)
            if self.y - alto < self._limite_inferior():
                self._nueva_pagina()
                self._cabecera_seccion(n, sec, continuacion=True)
            self._dibujar_fila(sec, fila, alto)
            self.y -= alto + SEP_FILAS
        self.y -= SEP_SECCIONES - SEP_FILAS

    # --------------------------------------------------------------- filas
    @staticmethod
    def _agrupar_filas(campos: list[Campo]) -> list[list[tuple[Campo, int]]]:
        """Agrupa campos en filas; devuelve [(campo, columna_inicial), ...]."""
        filas, actual, col = [], [], 0

        def cerrar(estirar: bool):
            # Si la fila queda incompleta (el siguiente campo no cabe, o es la
            # última fila y tiene varios campos), el último campo se estira
            # hasta el margen para no dejar huecos.
            if estirar and col < COLUMNAS:
                ultimo, inicio = actual[-1]
                actual[-1] = (replace(ultimo, ancho=COLUMNAS - inicio), inicio)
            filas.append(actual)

        for campo in campos:
            if actual and (campo.nueva_fila or col + campo.ancho > COLUMNAS):
                cerrar(estirar=not campo.nueva_fila)
                actual, col = [], 0
            actual.append((campo, col))
            col += campo.ancho
        if actual:
            cerrar(estirar=len(actual) > 1)
        return filas

    @staticmethod
    def _ancho(campo: Campo) -> float:
        return campo.ancho * ANCHO_COL + (campo.ancho - 1) * HUECO

    def _lineas_etiqueta(self, campo: Campo) -> list[str]:
        if campo.tipo in TIPOS_SIN_ETIQUETA_SUPERIOR or not campo.etiqueta:
            return []
        texto = campo.etiqueta + (" (dd/mm/aaaa)" if campo.tipo == "fecha" else "") \
            + (" *" if campo.obligatorio else "")
        return simpleSplit(texto, FUENTE, TAM_ETIQ, self._ancho(campo))

    def _alto_etiquetas(self, fila) -> float:
        return max((len(self._lineas_etiqueta(c)) * INTERLINEA_ETIQ for c, _ in fila), default=0) \
            + (2 if any(self._lineas_etiqueta(c) for c, _ in fila) else 0)

    def _alto_fila(self, fila) -> float:
        alto_etq = self._alto_etiquetas(fila)
        alto = 0.0
        for campo, _ in fila:
            cuerpo = self._alto_cuerpo(campo)
            if campo.tipo not in TIPOS_SIN_ETIQUETA_SUPERIOR:
                cuerpo += alto_etq
            alto = max(alto, cuerpo)
        return alto

    def _num_cols_opciones(self, campo: Campo) -> int:
        if campo.columnas_opciones:
            return max(1, int(campo.columnas_opciones))
        return max(1, min(len(campo.opciones), campo.ancho // 4))

    def _lineas_opcion(self, campo: Campo, texto: str) -> list[str]:
        ncol = self._num_cols_opciones(campo)
        ancho = (self._ancho(campo) - (ncol - 1) * HUECO) / ncol - TAM_CASILLA - 4
        return simpleSplit(texto, FUENTE, TAM_ETIQ + 0.5, ancho)

    def _alto_opciones(self, campo: Campo) -> float:
        ncol = self._num_cols_opciones(campo)
        altos = [max(ALTO_OPCION, len(self._lineas_opcion(campo, o.etiqueta)) * INTERLINEA_ETIQ + 4)
                 for o in campo.opciones]
        total = 0.0
        for i in range(0, len(altos), ncol):
            total += max(altos[i:i + ncol])
        return total

    def _alto_cuerpo(self, campo: Campo) -> float:
        t = campo.tipo
        if t == "texto_largo":
            return campo.alto or campo.lineas * ALTO_LINEA_MULTI + 6
        if t == "casilla":
            texto = campo.etiqueta + (" *" if campo.obligatorio else "")
            lineas = simpleSplit(texto, FUENTE, TAM_ETIQ + 0.5, self._ancho(campo) - TAM_CASILLA - 5)
            return max(TAM_CASILLA + 2, len(lineas) * INTERLINEA_ETIQ + 2)
        if t in ("casillas", "opciones"):
            return self._alto_opciones(campo)
        if t == "firma":
            return campo.alto or 62
        if t == "tabla":
            return 14 + campo.filas * 16
        if t == "informativo":
            par = Paragraph(_escapar(campo.texto), ESTILO_INFO)
            return par.wrap(self._ancho(campo), 2000)[1] + 2
        if t == "tabla_info":
            return self._tabla_info(campo).wrap(self._ancho(campo), 2000)[1]
        return campo.alto or ALTO_CAJA

    def _dibujar_fila(self, sec: Seccion, fila, alto: float):
        alto_etq = self._alto_etiquetas(fila)
        for campo, col in fila:
            x = MARGEN + col * (ANCHO_COL + HUECO)
            y_top = self.y
            lineas = self._lineas_etiqueta(campo)
            if lineas:
                self._dibujar_etiqueta(campo, lineas, x, y_top)
            if campo.tipo not in TIPOS_SIN_ETIQUETA_SUPERIOR:
                y_top -= alto_etq
            self._dibujar_cuerpo(sec, campo, x, y_top)

    def _dibujar_etiqueta(self, campo: Campo, lineas: list[str], x: float, y_top: float):
        c = self.c
        c.setFillColor(GRIS_TEXTO)
        yy = y_top - TAM_ETIQ
        for i, linea in enumerate(lineas):
            c.setFont(FUENTE, TAM_ETIQ)
            if campo.obligatorio and i == len(lineas) - 1 and linea.endswith("*"):
                c.drawString(x, yy, linea[:-1])
                c.setFillColor(ROJO)
                c.drawString(x + c.stringWidth(linea[:-1], FUENTE, TAM_ETIQ), yy, "*")
                c.setFillColor(GRIS_TEXTO)
            else:
                c.drawString(x, yy, linea)
            yy -= INTERLINEA_ETIQ

    # -------------------------------------------------------------- campos
    def _comunes(self, campo: Campo) -> dict:
        # El widget es transparente y sin borde: el aspecto lo da el marco estático
        # dibujado en la página (``_marco``), idéntico en todos los visores.
        return dict(borderColor=None, fillColor=None, textColor=colors.black,
                    borderWidth=0, forceBorder=False, tooltip=campo.ayuda or campo.etiqueta or campo.id)

    def _marco(self, x: float, y: float, w: float, h: float):
        """Marco estático bajo el widget: se ve igual en todos los visores y al imprimir."""
        c = self.c
        c.setStrokeColor(GRIS_BORDE)
        c.setFillColor(FONDO_CAMPO)
        c.setLineWidth(0.6)
        c.rect(x, y, w, h, stroke=1, fill=1)

    def _marco_casilla(self, x: float, y: float, circulo: bool = False):
        c = self.c
        c.setStrokeColor(GRIS_BORDE)
        c.setFillColor(FONDO_CAMPO)
        c.setLineWidth(0.6)
        if circulo:
            r = TAM_CASILLA / 2
            c.circle(x + r, y + r, r - 0.3, stroke=1, fill=1)
        else:
            c.rect(x, y, TAM_CASILLA, TAM_CASILLA, stroke=1, fill=1)

    def _flags(self, campo: Campo, *extra: str) -> str:
        flags = list(extra)
        if campo.obligatorio:
            flags.append("required")
        return " ".join(flags)

    def _registrar(self, nombre: str, campo: Campo, tipo: str | None = None):
        from .validaciones import acciones_js
        tipo = tipo or campo.tipo
        self.res.tipos[nombre] = tipo
        js = acciones_js(tipo, campo.decimales)
        if js:
            self.res.acciones[nombre] = js

    def _dibujar_cuerpo(self, sec: Seccion, campo: Campo, x: float, y_top: float):
        c, af = self.c, self.c.acroForm
        t = campo.tipo
        nombre = nombre_campo(sec, campo)
        w = self._ancho(campo)
        h = self._alto_cuerpo(campo)
        valor = "" if campo.valor is None else str(campo.valor)

        if t in ("texto", "numero", "importe", "fecha", "email", "telefono", "nif", "cp", "iban"):
            self._marco(x, y_top - h, w, h)
            maxlen = campo.max or {"cp": 5, "fecha": 10, "nif": 12, "iban": 34}.get(t, 0)
            af.textfield(name=nombre, value=valor, x=x, y=y_top - h, width=w, height=h,
                         fontName=FUENTE, fontSize=9, fieldFlags=self._flags(campo),
                         maxlen=maxlen or None, **self._comunes(campo))
            self._registrar(nombre, campo)

        elif t == "texto_largo":
            self._marco(x, y_top - h, w, h)
            af.textfield(name=nombre, value=valor, x=x, y=y_top - h, width=w, height=h,
                         fontName=FUENTE, fontSize=9, fieldFlags=self._flags(campo, "multiline"),
                         maxlen=campo.max or None, **self._comunes(campo))
            self._registrar(nombre, campo)

        elif t == "lista":
            self._marco(x, y_top - h, w, h)
            # Opción en blanco " ": reportlab falla con valor vacío en desplegables.
            opciones = [(" ", " ")] + [(o.etiqueta, o.valor) for o in campo.opciones]
            af.choice(name=nombre, value=valor or " ", options=opciones, x=x, y=y_top - h, width=w,
                      height=h, fontName=FUENTE, fontSize=9,
                      fieldFlags=self._flags(campo, "combo"), **self._comunes(campo))
            self._registrar(nombre, campo)

        elif t == "casilla":
            texto = campo.etiqueta + (" *" if campo.obligatorio else "")
            self._marco_casilla(x, y_top - TAM_CASILLA - 1)
            af.checkbox(name=nombre, checked=bool(campo.valor), x=x, y=y_top - TAM_CASILLA - 1,
                        size=TAM_CASILLA, buttonStyle="check", fieldFlags=self._flags(campo),
                        **self._comunes(campo))
            self._texto_opcion(texto, x + TAM_CASILLA + 5, y_top,
                               w - TAM_CASILLA - 5, rojo_final=campo.obligatorio)
            self._registrar(nombre, campo)

        elif t in ("casillas", "opciones"):
            self._dibujar_opciones(nombre, campo, x, y_top, w)

        elif t == "tabla":
            self._dibujar_tabla(nombre, campo, x, y_top, w)

        elif t == "firma":
            c.setStrokeColor(GRIS_BORDE)
            c.setFillColor(colors.HexColor("#FBFCFE"))
            c.setLineWidth(0.6)
            c.rect(x, y_top - h, w, h, fill=1)
            c.setFont(FUENTE_I, 6.5)
            c.setFillColor(GRIS_BORDE)
            c.drawCentredString(x + w / 2, y_top - h + 4, "Firma manuscrita o electrónica")
            self.res.firmas.append(CampoFirma(nombre, self.pagina, (x, y_top - h, x + w, y_top)))
            self.res.tipos[nombre] = "firma"

        elif t == "informativo":
            par = Paragraph(_escapar(campo.texto), ESTILO_INFO)
            _, ph = par.wrap(w, 2000)
            par.drawOn(c, x, y_top - ph)

        elif t == "tabla_info":
            tabla = self._tabla_info(campo)
            _, th = tabla.wrap(w, 2000)
            tabla.drawOn(c, x, y_top - th)

    def _texto_opcion(self, texto: str, x: float, y_top: float, ancho: float, rojo_final=False):
        c = self.c
        lineas = simpleSplit(texto, FUENTE, TAM_ETIQ + 0.5, ancho)
        yy = y_top - TAM_ETIQ - 0.5
        for i, linea in enumerate(lineas):
            c.setFont(FUENTE, TAM_ETIQ + 0.5)
            c.setFillColor(GRIS_TEXTO)
            if rojo_final and i == len(lineas) - 1 and linea.endswith("*"):
                c.drawString(x, yy, linea[:-1])
                c.setFillColor(ROJO)
                c.drawString(x + c.stringWidth(linea[:-1], FUENTE, TAM_ETIQ + 0.5), yy, "*")
            else:
                c.drawString(x, yy, linea)
            yy -= INTERLINEA_ETIQ

    def _dibujar_opciones(self, nombre: str, campo: Campo, x0: float, y_top: float, w: float):
        af = self.c.acroForm
        ncol = self._num_cols_opciones(campo)
        ancho_col = (w - (ncol - 1) * HUECO) / ncol
        seleccion = campo.valor if isinstance(campo.valor, list) else [campo.valor]
        seleccion = {str(v) for v in seleccion if v is not None}
        y = y_top
        for i in range(0, len(campo.opciones), ncol):
            grupo = campo.opciones[i:i + ncol]
            alto = max(max(ALTO_OPCION, len(self._lineas_opcion(campo, o.etiqueta)) * INTERLINEA_ETIQ + 4)
                       for o in grupo)
            for j, op in enumerate(grupo):
                x = x0 + j * (ancho_col + HUECO)
                yb = y - TAM_CASILLA - 1
                self._marco_casilla(x, yb, circulo=campo.tipo == "opciones")
                if campo.tipo == "opciones":
                    af.radio(name=nombre, value=_valor_pdf(op.valor), selected=op.valor in seleccion,
                             x=x, y=yb, size=TAM_CASILLA, buttonStyle="circle", shape="circle",
                             fieldFlags=self._flags(campo, "noToggleToOff", "radio"),
                             **self._comunes(campo))
                else:
                    nombre_op = f"{nombre}_{_valor_pdf(op.valor)}"
                    af.checkbox(name=nombre_op, checked=op.valor in seleccion, x=x, y=yb,
                                size=TAM_CASILLA, buttonStyle="check", fieldFlags=self._flags(campo),
                                **self._comunes(campo) | {"tooltip": op.etiqueta})
                    self.res.tipos[nombre_op] = "casilla"
                self._texto_opcion(op.etiqueta, x + TAM_CASILLA + 4, y, ancho_col - TAM_CASILLA - 4)
            y -= alto
        if campo.tipo == "opciones":
            self.res.tipos[nombre] = "opciones"

    def _dibujar_tabla(self, nombre: str, campo: Campo, x0: float, y_top: float, w: float):
        c, af = self.c, self.c.acroForm
        total = sum(col.ancho for col in campo.columnas)
        anchos = [w * col.ancho / total for col in campo.columnas]
        c.setFillColor(colors.HexColor("#E8EDF3"))
        c.rect(x0, y_top - 14, w, 14, stroke=0, fill=1)
        x = x0
        for col, a in zip(campo.columnas, anchos):
            c.setFont(FUENTE_N, 7)
            c.setFillColor(GRIS_TEXTO)
            texto = simpleSplit(col.etiqueta, FUENTE_N, 7, a - 4)
            c.drawString(x + 2, y_top - 10, texto[0] if texto else "")
            x += a
        y = y_top - 14
        for f in range(1, campo.filas + 1):
            x = x0
            for k, (col, a) in enumerate(zip(campo.columnas, anchos), start=1):
                nom = f"{nombre}_f{f}_c{k}"
                self._marco(x, y - 16, a, 16)
                af.textfield(name=nom, x=x, y=y - 16, width=a, height=16, fontName=FUENTE,
                             fontSize=8.5, fieldFlags="", maxlen=None,
                             **self._comunes(campo) | {"tooltip": f"{col.etiqueta} (fila {f})"})
                self._registrar(nom, campo, col.tipo)
                x += a
            y -= 16

    def _tabla_info(self, campo: Campo) -> Table:
        w = self._ancho(campo)
        datos = [[Paragraph(_escapar(k), ESTILO_TABLA_N), Paragraph(_escapar(v), ESTILO_TABLA)]
                 for k, v in campo.filas_info]
        tabla = Table(datos, colWidths=[w * 0.24, w * 0.76])
        tabla.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.4, GRIS_BORDE),
            ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E8EDF3")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 2.5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
        ]))
        return tabla


def _valor_pdf(valor: str) -> str:
    """Convierte un valor de opción en un nombre PDF seguro (sin espacios ni acentos)."""
    import unicodedata
    v = unicodedata.normalize("NFKD", valor).encode("ascii", "ignore").decode()
    v = "".join(ch if ch.isalnum() else "_" for ch in v).strip("_")
    return v or "op"


def maquetar(form: Formulario) -> ResultadoMaquetacion:
    """Maqueta en dos pasadas para poder imprimir «Página X de Y»."""
    primera = Maquetador(form).maquetar()
    return Maquetador(form, total_paginas=primera.paginas).maquetar()
