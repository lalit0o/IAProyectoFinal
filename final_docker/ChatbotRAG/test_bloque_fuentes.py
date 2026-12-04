import hashlib
import unittest

from comparar_generacion import leer
from extraer_originales import Parser, bloques_editoriales
from fuentes_aprobadas import NUEVAS_FUENTES
from preparar_fragmentos import separar_documento
from pathlib import Path


CARPETA = Path(__file__).resolve().parent


class BloqueFuentesTest(unittest.TestCase):
    def test_secciones_y_alcance_aprobados(self):
        for nombre, config in NUEVAS_FUENTES.items():
            metadata, cuerpo = separar_documento((CARPETA / "fuentes" / (nombre + ".md")).read_text(encoding="utf-8"))
            titulos = [s.split("\n", 1)[0] for s in cuerpo.split("\n## ")[1:]]
            self.assertEqual(titulos, config["secciones_incluir"])
            self.assertEqual(metadata["alcance"], config["alcance"])
            self.assertNotIn("Pregunte al experto", cuerpo)
            self.assertNotIn("configuración del reproductor de YouTube", cuerpo)

    def test_se_conserva_copia_anterior_sin_indexarla(self):
        actual = CARPETA / "fuentes/agenesia_prevalencia_scielo_2020.md"
        anterior = CARPETA / "historial/antes_bloque_nidcr_editorial_2020" / actual.name
        metadata, cuerpo = separar_documento(actual.read_text(encoding="utf-8"))
        self.assertEqual(cuerpo, separar_documento(anterior.read_text(encoding="utf-8"))[1])
        self.assertEqual(metadata["reemplazada_por"], "agenesia_prevalencia_editorial_2020_es")
        corpus = leer(CARPETA / "fragmentos/corpus_dental.json")
        self.assertNotIn(metadata["id"], {f["fuente_id"] for f in corpus})
        catalogo = {e["id"]: e for e in leer(CARPETA / "catalogo_fuentes.json")}
        self.assertEqual(catalogo[metadata["id"]]["estado"], "sustituida")

    def test_licencia_editorial_tiene_su_propia_evidencia(self):
        metadata, _ = separar_documento((CARPETA / "fuentes/agenesia_prevalencia_editorial_2020.md").read_text(encoding="utf-8"))
        ficha = (CARPETA / metadata["ficha_licencia_html"]).read_bytes()
        self.assertEqual(hashlib.sha256(ficha).hexdigest(), metadata["sha256_ficha_licencia"])
        self.assertIn("creativecommons.org/licenses/by/4.0", ficha.decode("utf-8"))
        self.assertEqual(metadata["licencia"], "CC BY 4.0")
        self.assertIn("revistas.ulatina.ac.cr", metadata["url_texto_original"])

    def test_unir_maquetacion_no_reescribe_las_palabras(self):
        parser = Parser()
        parser.feed('<div class="t">INTRODUCCIÓN</div><div class="t">Una ano-</div><div class="t">malía dental.</div>')
        self.assertEqual(bloques_editoriales(list(parser.raiz.nodos())), [("h", "INTRODUCCIÓN"), ("p", "Una anomalía dental.")])

    def test_nuevas_fuentes_conservan_contexto_en_fragmentos(self):
        corpus = leer(CARPETA / "fragmentos/corpus_dental.json")
        ids = {m["id"] for m in NUEVAS_FUENTES.values()}
        for f in corpus:
            if f["fuente_id"] in ids:
                self.assertTrue(f["alcance"])
                self.assertTrue(f["verificacion_literal"])
                self.assertTrue(f["origen_html"])
        self.assertTrue(ids.issubset({f["fuente_id"] for f in corpus}))
