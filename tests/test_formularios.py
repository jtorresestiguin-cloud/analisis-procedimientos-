import io
import tempfile
import unittest
from pathlib import Path

from pypdf import PdfReader, PdfWriter

import formularios_pdf as fp
from formularios_pdf import asistente, cli
from formularios_pdf.extraccion import extraer, validar_datos
from formularios_pdf.modelo import ErrorDefinicion, desde_dict, listar_procedimientos, ruta_procedimiento
from formularios_pdf.validaciones import cp_valido, email_valido, iban_valido, nif_valido

MINIMO = {
    "formulario": {"titulo": "Prueba", "organismo": {"nombre": "Organismo X"}},
    "secciones": [{"id": "datos", "titulo": "Datos", "campos": [
        {"id": "nif", "tipo": "nif", "etiqueta": "NIF", "obligatorio": True, "ancho": 6},
        {"id": "fecha", "tipo": "fecha", "etiqueta": "Fecha", "ancho": 6},
        {"id": "tipo", "tipo": "opciones", "etiqueta": "Tipo", "opciones": ["Uno", "Dos"]},
        {"id": "docs", "tipo": "casillas", "opciones": ["A", "B"]},
        {"id": "provincia", "tipo": "lista", "opciones": ["Madrid", "Toledo"]},
        {"id": "acepto", "tipo": "casilla", "etiqueta": "Acepto"},
        {"id": "firma", "tipo": "firma", "etiqueta": "Firma"},
    ]}],
}


class TestValidaciones(unittest.TestCase):
    def test_nif(self):
        self.assertTrue(nif_valido("12345678Z"))
        self.assertTrue(nif_valido("12.345.678-z"))
        self.assertFalse(nif_valido("12345678A"))
        self.assertTrue(nif_valido("X1234567L"))   # NIE
        self.assertTrue(nif_valido("B12345674"))   # CIF con dígito de control
        self.assertTrue(nif_valido("Q2826000H"))   # CIF de organismo público (letra)
        self.assertFalse(nif_valido("B12345670"))

    def test_iban(self):
        self.assertTrue(iban_valido("ES91 2100 0418 4502 0005 1332"))
        self.assertFalse(iban_valido("ES91 2100 0418 4502 0005 1333"))
        self.assertFalse(iban_valido("ES91 2100"))

    def test_otros(self):
        self.assertTrue(email_valido("persona@ejemplo.es"))
        self.assertFalse(email_valido("persona@ejemplo"))
        self.assertTrue(cp_valido("28001"))
        self.assertFalse(cp_valido("53001"))


class TestModelo(unittest.TestCase):
    def test_plantillas_validas(self):
        for clave in listar_procedimientos():
            with self.subTest(clave):
                form = fp.cargar(ruta_procedimiento(clave))
                self.assertGreater(len(form.secciones), 3)
                self.assertEqual(form.avisos, [])

    def test_incluir_omitir_modificar(self):
        datos = {"formulario": {"titulo": "T"}, "secciones": [{
            "incluir": "solicitante", "titulo": "Entidad",
            "omitir": ["apellido1", "apellido2"],
            "modificar": {"nif": {"etiqueta": "CIF"}},
            "campos_adicionales": [{"id": "web", "etiqueta": "Web"}],
        }]}
        sec = desde_dict(datos).secciones[0]
        ids = [c.id for c in sec.campos]
        self.assertEqual(sec.titulo, "Entidad")
        self.assertNotIn("apellido1", ids)
        self.assertEqual(ids[-1], "web")
        self.assertEqual(next(c for c in sec.campos if c.id == "nif").etiqueta, "CIF")

    def test_secciones_opcionales(self):
        ruta = ruta_procedimiento("instancia_general")
        con = [s.id for s in fp.cargar(ruta).secciones]
        sin = [s.id for s in fp.cargar(ruta, {"representante": False}).secciones]
        self.assertIn("representante", con)
        self.assertNotIn("representante", sin)

    def test_variables(self):
        form = fp.cargar(ruta_procedimiento("instancia_general"))
        rgpd = form.secciones[[s.id for s in form.secciones].index("proteccion_datos")]
        self.assertEqual(rgpd.campos[0].filas_info[0][1], "Ayuntamiento de Ejemplo")

    def test_errores(self):
        casos = [
            {"secciones": []},
            {"formulario": {"titulo": "T"}, "secciones": [{"id": "a", "campos": [{"id": "x", "tipo": "raro"}]}]},
            {"formulario": {"titulo": "T"}, "secciones": [{"id": "a", "campos": [{"id": "x", "ancho": 13}]}]},
            {"formulario": {"titulo": "T"}, "secciones": [{"id": "a", "campos": [{"id": "x"}, {"id": "x"}]}]},
            {"formulario": {"titulo": "T"}, "secciones": [{"id": "a", "campos": [{"id": "x", "tipo": "lista"}]}]},
            {"formulario": {"titulo": "T"}, "secciones": [{"incluir": "no_existe"}]},
        ]
        for datos in casos:
            with self.subTest(datos=datos), self.assertRaises(ErrorDefinicion):
                desde_dict(datos)


class TestGeneracion(unittest.TestCase):
    def setUp(self):
        self.pdf = fp.generar_bytes(desde_dict(MINIMO))
        self.lector = PdfReader(io.BytesIO(self.pdf))

    def test_campos(self):
        campos = self.lector.get_fields()
        for nombre in ("datos_nif", "datos_fecha", "datos_tipo", "datos_docs_A",
                       "datos_docs_B", "datos_provincia", "datos_acepto", "datos_firma"):
            self.assertIn(nombre, campos)
        self.assertEqual(campos["datos_firma"]["/FT"], "/Sig")
        self.assertTrue(int(campos["datos_nif"]["/Ff"]) & 2)  # obligatorio

    def test_javascript(self):
        acciones = {}
        for anot in self.lector.pages[0]["/Annots"]:
            a = anot.get_object()
            if "/AA" in a:
                acciones[str(a["/T"])] = a["/AA"]
        self.assertIn("TRWAGMYFPDXBNJZSQVHLCKE", acciones["datos_nif"]["/V"]["/JS"])
        self.assertIn("AFDate_FormatEx", acciones["datos_fecha"]["/F"]["/JS"])

    def test_metadatos(self):
        self.assertEqual(self.lector.metadata.title, "Prueba")
        self.assertEqual(self.lector.trailer["/Root"]["/Lang"], "es-ES")

    def test_todas_las_plantillas_generan(self):
        for clave in listar_procedimientos():
            with self.subTest(clave):
                pdf = fp.generar_bytes(fp.cargar(ruta_procedimiento(clave)))
                self.assertGreater(len(PdfReader(io.BytesIO(pdf)).get_fields()), 15)

    def test_paginacion(self):
        muchos = {"formulario": {"titulo": "Largo"}, "secciones": [
            {"id": f"s{i}", "titulo": f"S{i}", "campos": [{"id": "t", "tipo": "texto_largo", "lineas": 10}]}
            for i in range(12)]}
        lector = PdfReader(io.BytesIO(fp.generar_bytes(desde_dict(muchos))))
        self.assertGreater(len(lector.pages), 2)
        self.assertIn(f"de {len(lector.pages)}", lector.pages[-1].extract_text())


class TestRellenoYExtraccion(unittest.TestCase):
    def test_ida_y_vuelta(self):
        form = desde_dict(MINIMO)
        escritor = PdfWriter(clone_from=PdfReader(io.BytesIO(fp.generar_bytes(form))))
        escritor.update_page_form_field_values(
            escritor.pages[0],
            {"datos_nif": "12345678A", "datos_fecha": "01/02/2026", "datos_tipo": "/Dos",
             "datos_docs_A": "/Yes", "datos_provincia": "Toledo"},
            auto_regenerate=False)
        with tempfile.TemporaryDirectory() as d:
            ruta = Path(d) / "relleno.pdf"
            escritor.write(ruta)
            datos = extraer(ruta)
        self.assertEqual(datos["datos_nif"], "12345678A")
        self.assertEqual(datos["datos_tipo"], "Dos")
        self.assertIs(datos["datos_docs_A"], True)
        self.assertIs(datos["datos_docs_B"], False)
        self.assertEqual(datos["datos_provincia"], "Toledo")
        errores = validar_datos(form, datos)
        self.assertEqual(len(errores), 1)
        self.assertIn("NIF", errores[0])


class TestAsistenteYCli(unittest.TestCase):
    def test_asistente(self):
        respuestas = iter([
            "",                       # título
            "",                       # subtítulo
            "Diputación de Prueba",   # organismo
            "Área de Cultura",        # unidad
            "",                       # DIR3
            "",                       # escudo
            "",                       # nombre procedimiento
            "CUL-01",                 # código
            "",                       # SIA
            "n",                      # registro
            "",                       # finalidad RGPD
            "n",                      # ¿representante?
            "s",                      # ¿documentación?
            "n",                      # ¿mantener documentos?
            "Memoria; Presupuesto",   # nuevos documentos
        ])
        datos = asistente.ejecutar("instancia_general", preguntar=lambda _: next(respuestas),
                                   mostrar=lambda _: None)
        form = desde_dict(datos)
        self.assertEqual(form.organismo["nombre"], "Diputación de Prueba")
        self.assertFalse(form.registro)
        ids = [s.id for s in form.secciones]
        self.assertNotIn("representante", ids)
        docs = form.secciones[ids.index("documentacion")].campos[0]
        self.assertEqual([o.etiqueta for o in docs.opciones], ["Memoria", "Presupuesto"])

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            yaml_ = Path(d) / "f.yaml"
            self.assertEqual(cli.main(["nuevo", "-p", "solicitud_subvencion", "--por-defecto",
                                       "-o", str(yaml_)]), 0)
            self.assertTrue(yaml_.with_suffix(".pdf").exists())
            self.assertEqual(cli.main(["validar", str(yaml_)]), 0)
            self.assertEqual(cli.main(["generar", str(yaml_), "-o", str(Path(d) / "x.pdf"),
                                       "--sin", "representante"]), 0)


if __name__ == "__main__":
    unittest.main()
