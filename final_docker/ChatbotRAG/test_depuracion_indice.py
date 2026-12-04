"""Evitar que la depuración descarte explicaciones o altere sus palabras."""

import unittest
from pathlib import Path

from comparar_generacion import leer
from preparar_fragmentos import bloques_de_publicacion, depurar_para_indice, separar_documento

CARPETA = Path(__file__).resolve().parent


class DepuracionIndiceTest(unittest.TestCase):
    def test_excluye_descargas_conservando_explicacion_literal(self):
        medico = "La única forma de eliminar el sarro es con una limpieza dental."
        original = medico + "\n\nDownload PDF in Spanish: 4 pages\n\nDescargar PDF en inglés : 4 páginas"
        excluidos = []
        self.assertEqual(depurar_para_indice("Consejos útiles", original, exclusiones=excluidos), medico)
        self.assertEqual(len(excluidos), 2)

    def test_bibliografia_no_se_confunde_con_explicacion(self):
        for titulo in ("BIBLIOGRAFÍA", "Referencias", "References"):
            self.assertEqual(depurar_para_indice(titulo, "Artículo citado."), "")
        explicacion = "Consulte las referencias de su dentista sobre higiene oral."
        self.assertEqual(depurar_para_indice("Consejos útiles", explicacion), explicacion)

    def test_bibliografia_sin_encabezado_markdown(self):
        self.assertEqual(depurar_para_indice("Texto original", "Explicación.\n\nReferencias\n\nAutor, 2020."), "Explicación.")

    def test_tarjeta_completa_se_excluye_sin_recortar_texto_clinico(self):
        metadata, _ = separar_documento((CARPETA / "fuentes/higiene_oral_nidcr.md").read_text(encoding="utf-8"))
        publicaciones = bloques_de_publicacion(metadata)
        titulo = "El cepillado: Información para cuidadores"
        self.assertIn(titulo, publicaciones)
        texto = "Cepíllese los dientes.\n\n" + titulo + "\n\nHoja informativa para cuidadores sobre el cepillado de los dientes en pacientes mayores."
        self.assertEqual(depurar_para_indice("Cepíllese los dientes", texto, publicaciones), "Cepíllese los dientes.")

    def test_corpus_activo_no_contiene_descargas_ni_secciones_bibliograficas(self):
        for f in leer(CARPETA / "fragmentos/corpus_dental.json"):
            self.assertNotIn("Download PDF", f["texto"])
            self.assertNotIn("Descargar PDF", f["texto"])
            self.assertNotIn(f["seccion"].lower(), {"bibliografía", "referencias"})


if __name__ == "__main__":
    unittest.main()
