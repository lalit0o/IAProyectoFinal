"""Integridad del corpus, referencias y compatibilidad con los ejercicios iniciales."""

import unittest
import hashlib
from pathlib import Path

from comparar_generacion import leer
from preparar_fragmentos import separar_documento


CARPETA = Path(__file__).resolve().parent


class CorpusDentalTest(unittest.TestCase):
    def test_fuentes_y_categorias(self):
        corpus = leer(CARPETA / "fragmentos/corpus_dental.json")
        self.assertEqual(len(corpus), len({f["id"] for f in corpus}))
        categorias = set()
        fuentes = {}
        for ruta in (CARPETA / "fuentes").glob("*.md"):
            metadatos, cuerpo = separar_documento(ruta.read_text(encoding="utf-8"))
            fuentes[metadatos["id"]] = (metadatos, cuerpo)
        for f in corpus:
            self.assertTrue(f["texto"].strip())
            metadata, _ = fuentes[f["fuente_id"]]
            self.assertEqual(f["url"], metadata["url"])
            self.assertEqual(f["tipo_contenido"], metadata["tipo_contenido"])
            self.assertEqual(f["tipo_contenido"], "texto de la fuente")
            self.assertTrue(f["verificacion_literal"])
            categorias.update(f["categorias_modelo"])
        self.assertEqual(categorias, {"Caries", "Calculus", "Gingivitis", "Hypodontia", "Mouth Ulcer", "Tooth Discoloration"})

    def test_ejercicios_anteriores_conservan_ids_y_texto(self):
        corpus = {f["id"]: f for f in leer(CARPETA / "fragmentos/corpus_dental.json")}
        for f in leer(CARPETA / "fragmentos/caries_nidcr.json"):
            self.assertEqual(f["texto"], corpus[f["id"]]["texto"])
        for pregunta in leer(CARPETA / "preguntas_evaluacion.json"):
            self.assertTrue(set(pregunta["fragmentos_relevantes"]).issubset(corpus))

    def test_fuentes_no_verificadas_no_se_indexan(self):
        corpus = leer(CARPETA / "fragmentos/corpus_dental.json")
        urls_activas = {f["url"] for f in corpus}
        for pendiente in leer(CARPETA / "fuentes_pendientes.json"):
            self.assertNotIn(pendiente["url"], urls_activas)
        for entrada in leer(CARPETA / "catalogo_fuentes.json"):
            if entrada["estado"] == "excluida_sintesis":
                self.assertNotIn(entrada["url"], urls_activas)

    def test_originales_y_extracciones_conservan_sus_hashes(self):
        for informe in leer(CARPETA / "originales_html/verificacion_extraccion.json"):
            metadata, cuerpo = separar_documento((CARPETA / informe["archivo"]).read_text(encoding="utf-8"))
            html = (CARPETA / metadata["origen_html"]).read_bytes()
            self.assertEqual(hashlib.sha256(html).hexdigest(), informe["sha256_html"])
            self.assertEqual(hashlib.sha256(cuerpo.encode("utf-8")).hexdigest(), informe["sha256_cuerpo"])
            self.assertEqual(informe["bloques_extraidos"], informe["bloques_literales_comprobados"])


if __name__ == "__main__":
    unittest.main()
