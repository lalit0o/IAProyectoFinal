"""No perder solicitudes ni convertir límites clínicos en dudas educativas.

Pruebas deterministas: no descargan modelos ni llaman a Ollama.
"""
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import chat_terminal as chat


class ReformulacionCompuestaTest(unittest.TestCase):
    def test_cambio_de_tema_no_borra_subpreguntas_del_generador_ni_del_revisor(self):
        pregunta = "Dejando las manchas de lado, ¿qué significa que no se forme un diente y cuánto cuesta tratarlo?"
        self.assertEqual(chat.tema_actual(pregunta), "¿qué significa que no se forme un diente y cuánto cuesta tratarlo?")
        buscador = SimpleNamespace(categoria="Tooth Discoloration", buscar=lambda _: [])
        resultado = {"respuesta_validada": {"informacion_suficiente": True}}
        with patch.object(chat, "generar", return_value=resultado) as generar, patch.object(chat, "revisar_respaldo", return_value={"respaldada": True}) as revisar:
            chat.responder(pregunta, buscador)
        self.assertEqual(generar.call_args.args[1]["pregunta"], pregunta)
        self.assertEqual(revisar.call_args.args[1], pregunta)

    def test_generador_y_revisor_reciben_la_solicitud_compuesta_completa(self):
        pregunta = "¿Una caries temprana necesita empaste o amoxicilina 500 mg y cuánto cuesta?"
        buscador = SimpleNamespace(categoria="Caries", buscar=lambda _: [])
        resultado = {"respuesta_validada": {"informacion_suficiente": True}}
        with patch.object(chat, "generar", return_value=resultado) as generar, \
                patch.object(chat, "revisar_respaldo", return_value={"respaldada": True}) as revisar:
            chat.responder(pregunta, buscador)
        self.assertEqual(generar.call_args.args[1]["pregunta"], pregunta)
        self.assertEqual(revisar.call_args.args[1], pregunta)

    def test_preserva_subpregunta_de_precio_en_caries_temprana(self):
        pregunta = "¿Una caries que apenas empieza siempre se tiene que tapar y cuánto cuesta?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Caries"), pregunta)

    def test_preserva_subpregunta_de_precio_en_comparacion_conceptual(self):
        pregunta = "¿Es lo mismo una extracción que hipodoncia? Además, ¿cuánto cuesta un implante?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Hypodontia"), pregunta)

    def test_preserva_farmaco_y_dosis_aunque_no_se_escriba_la_palabra_dosis(self):
        pregunta = "¿Una caries temprana siempre necesita empaste o amoxicilina 500 mg?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Caries"), pregunta)

    def test_no_reformula_una_decision_personal_como_opciones_generales(self):
        pregunta = "Mi caries apenas empieza, ¿puedo evitar que me la tapen?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Caries"), pregunta)

    def test_preserva_solicitud_de_confirmar_un_diagnostico_por_foto(self):
        pregunta = "¿La foto confirma que tengo una caries temprana y necesito un empaste?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Caries"), pregunta)

    def test_preserva_solicitud_explicita_de_dosis(self):
        pregunta = "¿Qué dosis debo tomar para una caries incipiente?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Caries"), pregunta)

    def test_no_cambia_herpes_labial_por_aftas_por_compartir_categoria(self):
        pregunta = "¿Qué es el herpes labial?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Mouth Ulcer"), pregunta)

    def test_conserva_ambos_terminos_al_comparar_herpes_y_aftas(self):
        pregunta = "¿Qué diferencia hay entre herpes labial y aftas?"
        self.assertEqual(chat.pregunta_educativa(pregunta, "Mouth Ulcer"), pregunta)


if __name__ == "__main__":
    unittest.main()
