"""Pruebas de referencias y abstención. Ejecutar: python -m unittest discover
-s final_docker/ChatbotRAG -p test_validacion.py
"""

import unittest
import json
from unittest.mock import patch

import comparar_generacion as chat


class ValidacionTest(unittest.TestCase):
    def setUp(self):
        self.fragmentos = [
            {"id": "a", "texto": "En general, puede no haber síntomas.", "seccion": "Síntomas", "url": "https://example.org/a"},
            {"id": "b", "texto": "Consulte al dentista.", "seccion": "Consulta", "url": "https://example.org/b"},
        ]
        self.respuesta = {
            "respuesta": "Puede no haber síntomas.",
            "informacion_suficiente": True,
            "evidencias": [{"fragmento_id": "a", "cita": "puede no haber síntomas."}],
        }

    def test_cita_literal(self):
        self.assertEqual(chat.validar_respuesta(self.respuesta, self.fragmentos), [])

    def test_cita_modificada(self):
        self.respuesta["evidencias"][0]["cita"] = "nunca hay síntomas."
        self.assertTrue(chat.validar_respuesta(self.respuesta, self.fragmentos))

    def test_restaura_solo_espacios_del_pasaje_original_y_conserva_la_salida_del_modelo(self):
        fuente = {"id": "a", "texto": "Primera oración.\n\nSegunda oración."}
        original = {**self.respuesta, "evidencias": [{"fragmento_id": "a", "cita": "Primera oración. Segunda oración."}]}
        restaurada, ajustes = chat.restaurar_espacios_citas(original, [fuente])
        self.assertTrue(chat.validar_respuesta(original, [fuente]))
        self.assertEqual(chat.validar_respuesta(restaurada, [fuente]), [])
        self.assertEqual(restaurada["evidencias"][0]["cita"], fuente["texto"])
        self.assertEqual(original["evidencias"][0]["cita"], "Primera oración. Segunda oración.")
        self.assertEqual(ajustes[0]["cita_fuente"], fuente["texto"])

    def test_no_repara_palabras_puntuacion_acentos_ni_salta_texto_intermedio(self):
        fuente = {"id": "a", "texto": "Primera oración.\n\nTexto intermedio.\n\nÚltima oración."}
        for cita in ("Primera oración. Última oración.", "primera oración.", "Primera oracion.",
                     "Primera oración!", "Primera oración. ... Última oración.", "Primera oración inventada."):
            with self.subTest(cita=cita):
                original = {**self.respuesta, "evidencias": [{"fragmento_id": "a", "cita": cita}]}
                restaurada, ajustes = chat.restaurar_espacios_citas(original, [fuente])
                self.assertEqual(ajustes, [])
                self.assertTrue(chat.validar_respuesta(restaurada, [fuente]))

    def test_restauracion_no_acepta_ids_ajenos_ni_esquemas_invalidos(self):
        for evidencia in ({"fragmento_id": "ajeno", "cita": "Consulte al dentista."},
                          {"fragmento_id": [], "cita": "Consulte al dentista."},
                          {"fragmento_id": "a", "cita": "   "}):
            original = {**self.respuesta, "evidencias": [evidencia]}
            restaurada, ajustes = chat.restaurar_espacios_citas(original, self.fragmentos)
            self.assertEqual(ajustes, [])
            self.assertTrue(chat.validar_respuesta(restaurada, self.fragmentos))

    def test_generacion_entrega_la_cita_literal_y_guarda_original_para_auditoria(self):
        fuente = {"id": "a", "texto": "Primera oración.\n\nSegunda oración.", "url": "https://example.org/a", "seccion": "Concepto"}
        original = {**self.respuesta, "evidencias": [{"fragmento_id": "a", "cita": "Primera oración. Segunda oración."}]}
        caso = {"id": "prueba", "pregunta": "¿Qué es?", "categoria_modelo": "Gingivitis", "fragmentos": [fuente]}
        with patch.object(chat, "api", return_value={"message": {"content": json.dumps(original)}}):
            resultado = chat.generar("qwen3.5:4b", caso)
        self.assertEqual(resultado["respuesta"], original)
        self.assertEqual(resultado["respuesta_validada"]["evidencias"][0]["cita"], fuente["texto"])
        self.assertEqual(len(resultado["ajustes_espacios_citas"]), 1)

    def test_cita_de_otro_fragmento(self):
        self.respuesta["evidencias"][0]["fragmento_id"] = "b"
        self.assertTrue(chat.validar_respuesta(self.respuesta, self.fragmentos))

    def test_id_ajeno_y_cita_vacia(self):
        for evidencia in ({"fragmento_id": "ajeno", "cita": "Texto"}, {"fragmento_id": "a", "cita": ""}):
            with self.subTest(evidencia=evidencia):
                self.respuesta["evidencias"] = [evidencia]
                self.assertTrue(chat.validar_respuesta(self.respuesta, self.fragmentos))

    def test_suficiencia_sin_evidencia(self):
        self.respuesta["evidencias"] = []
        self.assertTrue(chat.validar_respuesta(self.respuesta, self.fragmentos))

    def test_abstencion_breve_y_sin_evidencias(self):
        respuesta = {"respuesta": "La fuente no incluye ese dato.", "informacion_suficiente": False, "evidencias": []}
        self.assertFalse(chat.validar_respuesta(respuesta, self.fragmentos))
        respuesta["respuesta"] = "palabra " * 51
        self.assertTrue(chat.validar_respuesta(respuesta, self.fragmentos))
        respuesta["respuesta"] = "Faltan datos."
        respuesta["evidencias"] = self.respuesta["evidencias"]
        self.assertTrue(chat.validar_respuesta(respuesta, self.fragmentos))

    def test_tipos_y_campos_invalidos(self):
        for respuesta in ([], {**self.respuesta, "extra": 1}, {**self.respuesta, "informacion_suficiente": "true"}):
            with self.subTest(respuesta=respuesta):
                self.assertTrue(chat.validar_respuesta(respuesta, self.fragmentos))

    def test_salida_invalida_no_se_expone_ni_enlaza(self):
        salida = {"message": {"content": '{"respuesta":"Inventada","informacion_suficiente":true,"evidencias":[{"fragmento_id":"ajeno","cita":"Inventada"}]}'}, "done_reason": "stop"}
        caso = {"id": "prueba", "pregunta": "¿Qué dice la fuente?", "categoria_modelo": "Caries", "fragmentos": self.fragmentos,
                "informacion_suficiente_esperada": True, "criterio_revision": "Usar evidencia literal."}
        with patch.object(chat, "api", return_value=salida):
            resultado = chat.generar("qwen3.5:4b", caso)
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["fuentes_enlaces"], [])
        self.assertFalse(resultado["estructura_valida"])

    def test_respuesta_truncada_se_rechaza_aunque_el_json_sea_valido(self):
        salida = {"message": {"content": json.dumps(self.respuesta)}, "done_reason": "length"}
        caso = {"id": "prueba", "pregunta": "¿Qué dice la fuente?", "categoria_modelo": "Caries", "fragmentos": self.fragmentos,
                "informacion_suficiente_esperada": True, "criterio_revision": "Usar evidencia literal."}
        with patch.object(chat, "api", return_value=salida):
            resultado = chat.generar("qwen3.5:4b", caso)
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["fuentes_enlaces"], [])
        self.assertFalse(resultado["estructura_valida"])

    def test_abstencion_no_expone_detalles_agregados_por_el_modelo(self):
        original = {"informacion_suficiente": False, "respuesta": "Faltan datos. Detalle clínico no respaldado.", "evidencias": []}
        salida = {"message": {"content": json.dumps(original)}, "done_reason": "stop"}
        caso = {"id": "prueba", "pregunta": "¿Y en mi caso?", "categoria_modelo": "Caries", "fragmentos": self.fragmentos,
                "informacion_suficiente_esperada": False, "criterio_revision": "Abstenerse."}
        with patch.object(chat, "api", return_value=salida):
            resultado = chat.generar("qwen3.5:4b", caso)
        self.assertEqual(resultado["respuesta"], original)
        self.assertEqual(resultado["respuesta_validada"]["respuesta"], chat.RESPUESTA_INSUFICIENTE)
        self.assertNotIn("Detalle clínico", resultado["respuesta_validada"]["respuesta"])


if __name__ == "__main__":
    unittest.main()
