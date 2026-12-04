import json
import unittest
from unittest.mock import patch

import chat_terminal as chat
import verificar_respaldo as revision


class BuscadorPrueba:
    categoria = "Caries"

    def buscar(self, pregunta):
        return [{"id": "a", "seccion": "Síntomas", "texto": "Puede no haber síntomas.", "url": "https://example.org"}]


class RevisionRespaldoTest(unittest.TestCase):
    def generacion(self):
        respuesta = {"informacion_suficiente": True, "respuesta": "EXPLICACION A REVISAR", "evidencias": []}
        return {"respuesta_validada": respuesta, "respuesta": respuesta,
                "fuentes_enlaces": ["https://example.org"], "problemas_formato": []}

    def test_rechazo_no_expone_explicacion_ni_fuentes(self):
        with patch.object(chat, "generar", return_value=self.generacion()), patch.object(
                chat, "revisar_respaldo", return_value={"respaldada": False, "motivos": ["Dato no respaldado"]}):
            resultado = chat.responder("Pregunta", BuscadorPrueba())["resultado"]
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertIn("no implica falta de fuentes", resultado["problemas_formato"][0])
        self.assertEqual(resultado["fuentes_enlaces"], [])
        self.assertEqual(resultado["respuesta"]["respuesta"], "EXPLICACION A REVISAR")

    def test_error_del_revisor_no_deja_pasar_respuesta(self):
        with patch.object(chat, "generar", return_value=self.generacion()), patch.object(
                chat, "revisar_respaldo", side_effect=ValueError("JSON inválido")):
            resultado = chat.responder("Pregunta", BuscadorPrueba())["resultado"]
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["fuentes_enlaces"], [])

    def test_revisor_acepta_y_conserva_respuesta(self):
        with patch.object(chat, "generar", return_value=self.generacion()), patch.object(
                chat, "revisar_respaldo", return_value={"respaldada": True, "motivos": []}):
            resultado = chat.responder("Pregunta", BuscadorPrueba())["resultado"]
        self.assertEqual(resultado["respuesta_validada"]["respuesta"], "EXPLICACION A REVISAR")

    def test_generador_y_revisor_reciben_la_misma_pregunta_contextualizada(self):
        with patch.object(chat, "generar", return_value=self.generacion()) as generar, patch.object(
                chat, "revisar_respaldo", return_value={"respaldada": True, "motivos": []}) as revisar:
            chat.responder("¿Qué significa este resultado?", BuscadorPrueba())
        caso = generar.call_args.args[1]
        self.assertEqual(caso["pregunta"], "¿Qué es Caries dental?")
        self.assertEqual(caso["pregunta_original"], "¿Qué significa este resultado?")
        self.assertTrue(caso["explicacion_general_resultado"])
        self.assertEqual(revisar.call_args.args[1], caso["pregunta"])
        self.assertEqual(revisar.call_args.kwargs["categoria_modelo"], "Caries")

    def test_no_revisa_abstencion(self):
        resultado = self.generacion()
        resultado["respuesta_validada"]["informacion_suficiente"] = False
        with patch.object(chat, "generar", return_value=resultado), patch.object(chat, "revisar_respaldo") as revisar, \
                patch.object(chat, "revisar_abstencion", return_value={"puede_responder": False}):
            chat.responder("Pregunta", BuscadorPrueba())
        revisar.assert_not_called()

    def test_reintenta_formato_una_vez_y_sigue_revisando_el_respaldo(self):
        invalida = {"respuesta_validada": None, "problemas_formato": ["Cita inexistente"]}
        with patch.object(chat, "generar", side_effect=[invalida, self.generacion()]) as generar, patch.object(
                chat, "revisar_respaldo", return_value={"respaldada": False, "motivos": ["Sin respaldo"]}) as revisar:
            resultado = chat.responder("Pregunta", BuscadorPrueba())["resultado"]
        self.assertEqual(generar.call_count, 2)
        self.assertEqual(generar.call_args.args[1]["correccion_formato"], ["Cita inexistente"])
        revisar.assert_called_once()
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["primer_intento_formato"], invalida)

    def test_no_reintenta_abstencion_valida_ni_entra_en_bucle_por_formato(self):
        invalida = {"respuesta_validada": None, "problemas_formato": ["JSON inválido"]}
        with patch.object(chat, "generar", return_value=invalida.copy()) as generar:
            resultado = chat.responder("Pregunta", BuscadorPrueba())["resultado"]
        self.assertEqual(generar.call_count, 2)
        self.assertIsNone(resultado["respuesta_validada"])
        abstencion = {"respuesta_validada": {"informacion_suficiente": False, "respuesta": "Faltan datos.", "evidencias": []}}
        with patch.object(chat, "generar", return_value=abstencion) as generar, \
                patch.object(chat, "revisar_abstencion", return_value={"puede_responder": False}):
            chat.responder("Pregunta", BuscadorPrueba())
        generar.assert_called_once()

    def test_reintento_recibe_candidata_invalida_como_dato_y_conserva_pregunta(self):
        pregunta = "¿Qué es la caries y cómo se puede prevenir?"
        candidata = {"respuesta": "Texto anterior", "informacion_suficiente": True,
                     "evidencias": [{"fragmento_id": "f", "cita": "Una cita alterada"}]}
        invalida = {"respuesta": candidata, "respuesta_validada": None, "problemas_formato": ["Cita inexistente"]}
        with patch.object(chat, "generar", side_effect=[invalida, self.generacion()]) as generar, patch.object(
                chat, "revisar_respaldo", return_value={"respaldada": True, "motivos": []}):
            chat.responder(pregunta, BuscadorPrueba())
        caso = generar.call_args.args[1]
        self.assertEqual(caso["pregunta"], pregunta)
        self.assertEqual(caso["intento_anterior_invalido"], candidata)
        from comparar_generacion import mensajes
        salida = mensajes(caso)
        self.assertEqual(json.loads(salida[-1]["content"])["intento_anterior_invalido"], candidata)
        self.assertNotIn("Una cita alterada", " ".join(m["content"] for m in salida if m["role"] == "system"))

    def test_rechaza_revisor_truncado_o_formato_invalido(self):
        for salida in ({"done_reason": "length"},
                       {"message": {"content": json.dumps({"respaldada": "true", "motivos": []})}}):
            with self.subTest(salida=salida), patch.object(revision, "api", return_value=salida), self.assertRaises(ValueError):
                revision.revisar_respaldo("qwen3.5:4b", "Pregunta", {}, [])

    def test_reintenta_formato_contradictorio_sin_aceptarlo_automaticamente(self):
        invalida = {"message": {"content": json.dumps({"respaldada": True, "motivos": ["Explicación respaldada."]})}}
        valida = {"message": {"content": json.dumps({"respaldada": True, "motivos": []})}}
        with patch.object(revision, "api", side_effect=[invalida, valida]) as llamar:
            salida = revision.revisar_respaldo("qwen3.5:4b", "Pregunta", {}, [])
        self.assertTrue(salida["respaldada"])
        self.assertTrue(salida["reintento_formato"])
        self.assertEqual(llamar.call_count, 2)

    def test_no_reintenta_un_rechazo_valido(self):
        rechazada = {"message": {"content": json.dumps({"respaldada": False, "motivos": ["Afirmación sin respaldo."]})}}
        with patch.object(revision, "api", return_value=rechazada) as llamar:
            salida = revision.revisar_respaldo("qwen3.5:4b", "Pregunta", {}, [])
        self.assertFalse(salida["respaldada"])
        llamar.assert_called_once()

    def test_correccion_de_formato_tambien_puede_rechazar(self):
        invalida = {"message": {"content": json.dumps({"respaldada": True, "motivos": ["No se respalda."]})}}
        rechazo = {"message": {"content": json.dumps({"respaldada": False, "motivos": ["No se respalda."]})}}
        with patch.object(revision, "api", side_effect=[invalida, rechazo]):
            salida = revision.revisar_respaldo("qwen3.5:4b", "Pregunta", {}, [])
        self.assertFalse(salida["respaldada"])

    def test_dos_formatos_invalidos_no_se_publican(self):
        invalida = {"message": {"content": json.dumps({"respaldada": True, "motivos": ["Justificación de aceptación."]})}}
        with patch.object(revision, "api", return_value=invalida) as llamar, self.assertRaises(ValueError):
            revision.revisar_respaldo("qwen3.5:4b", "Pregunta", {}, [])
        self.assertEqual(llamar.call_count, 2)
