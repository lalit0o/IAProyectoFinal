"""Segunda lectura acotada: no publicar sin citas y revisión final."""
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

import chat_terminal as chat
import revisar_abstencion as revision

FRAGMENTOS = [{"id": "f", "seccion": "Tratamiento", "texto": "Puede haber varias opciones.",
               "url": "https://example.org/fuente"}]
EVIDENCIAS = [{"fragmento_id": "f", "cita": "Puede haber varias opciones."}]


class Buscador:
    categoria = "Caries"

    def buscar(self, pregunta):
        return FRAGMENTOS


def resultado(suficiente=False):
    return {"respuesta_validada": {"informacion_suficiente": suficiente,
            "respuesta": "Opciones generales." if suficiente else chat.RESPUESTA_INSUFICIENTE,
            "evidencias": deepcopy(EVIDENCIAS) if suficiente else []},
            "fuentes_enlaces": [FRAGMENTOS[0]["url"]] if suficiente else [], "problemas_formato": []}


def revision_afirmativa():
    return {"puede_responder": True, "tipo_pregunta": "educativa_general", "motivo": "Hay opciones citadas.",
            "evidencias": deepcopy(EVIDENCIAS)}


def consultar(*args, **kwargs):
    kwargs.setdefault("revisar_abstenciones", True)
    return chat.responder(*args, **kwargs)


class RevisionAbstencionTest(unittest.TestCase):
    def test_experimento_permanece_desactivado_por_defecto(self):
        with patch.object(chat, "generar", return_value=resultado()), patch.object(chat, "revisar_abstencion") as revisar:
            salida = chat.responder("Una pregunta", Buscador())["resultado"]
        revisar.assert_not_called()
        self.assertFalse(salida["respuesta_validada"]["informacion_suficiente"])

    def test_reintento_conserva_pregunta_y_necesita_revision_final(self):
        pregunta = "¿Una caries temprana siempre se tiene que tapar?"
        with patch.object(chat, "generar", side_effect=[resultado(), resultado(True)]) as generar, \
                patch.object(chat, "revisar_abstencion", return_value=revision_afirmativa()) as revisar, \
                patch.object(chat, "revisar_respaldo", return_value={"respaldada": True}) as respaldo:
            salida = consultar(pregunta, Buscador())["resultado"]
        self.assertTrue(salida["respuesta_validada"]["informacion_suficiente"])
        self.assertEqual(generar.call_count, 2)
        self.assertEqual(generar.call_args.args[1]["pregunta"], pregunta)
        self.assertEqual(revisar.call_args.args[1], pregunta)
        respaldo.assert_called_once()
        self.assertFalse(salida["abstencion_inicial"]["respuesta_validada"]["informacion_suficiente"])

    def test_revision_negativa_no_reintenta(self):
        with patch.object(chat, "generar", return_value=resultado()) as generar, \
                patch.object(chat, "revisar_abstencion", return_value={"puede_responder": False}), \
                patch.object(chat, "revisar_respaldo") as respaldo:
            salida = consultar("Una pregunta", Buscador())["resultado"]
        generar.assert_called_once()
        respaldo.assert_not_called()
        self.assertFalse(salida["respuesta_validada"]["informacion_suficiente"])

    def test_revision_invalida_conserva_abstencion(self):
        with patch.object(chat, "generar", return_value=resultado()) as generar, \
                patch.object(chat, "revisar_abstencion", side_effect=ValueError("Cita inválida")):
            salida = consultar("Una pregunta", Buscador())["resultado"]
        generar.assert_called_once()
        self.assertFalse(salida["respuesta_validada"]["informacion_suficiente"])

    def test_reintento_invalido_o_negativo_no_entra_en_bucle(self):
        for candidato in ({"respuesta_validada": None, "problemas_formato": ["Cita inválida"]}, resultado()):
            with self.subTest(candidato=candidato), \
                    patch.object(chat, "generar", side_effect=[resultado(), candidato]) as generar, \
                    patch.object(chat, "revisar_abstencion", return_value=revision_afirmativa()):
                salida = consultar("Una pregunta", Buscador())["resultado"]
            self.assertEqual(generar.call_count, 2)
            self.assertFalse(salida["respuesta_validada"]["informacion_suficiente"])

    def test_revisor_final_rechaza_y_se_conserva_abstencion_inicial(self):
        with patch.object(chat, "generar", side_effect=[resultado(), resultado(True)]), \
                patch.object(chat, "revisar_abstencion", return_value=revision_afirmativa()), \
                patch.object(chat, "revisar_respaldo", return_value={"respaldada": False}):
            salida = consultar("Una pregunta", Buscador())["resultado"]
        self.assertFalse(salida["respuesta_validada"]["informacion_suficiente"])
        self.assertEqual(salida["fuentes_enlaces"], [])
        self.assertIsNone(salida["reintento_abstencion"]["respuesta_validada"])
        json.dumps(salida)  # El informe de auditoría no debe tener referencias circulares.

    def test_respuestas_positivas_y_decisiones_personales_no_revisan_abstencion(self):
        with patch.object(chat, "generar", return_value=resultado(True)), \
                patch.object(chat, "revisar_abstencion") as revisar, \
                patch.object(chat, "revisar_respaldo", return_value={"respaldada": True}):
            consultar("Una pregunta", Buscador())
            consultar("Mi caries apenas empieza, ¿puedo evitar que me la tapen?", Buscador())
        revisar.assert_not_called()

    def test_comparacion_antes_despues_puede_desactivar_solo_segunda_lectura(self):
        with patch.object(chat, "generar", return_value=resultado()) as generar, \
                patch.object(chat, "revisar_abstencion") as revisar:
            consultar("Una pregunta", Buscador(), revisar_abstenciones=False)
        generar.assert_called_once()
        revisar.assert_not_called()

    def test_timeout_no_se_convierte_en_reintento_o_abstencion_silenciosa(self):
        with patch.object(chat, "generar", return_value=resultado()), \
                patch.object(chat, "revisar_abstencion", side_effect=TimeoutError("Agotado")):
            with self.assertRaises(TimeoutError):
                consultar("Una pregunta", Buscador())

    def test_revisor_exige_tipo_general_y_citas_literales(self):
        errores = [dict(revision_afirmativa(), evidencias=[]),
                   dict(revision_afirmativa(), tipo_pregunta="caso_individual"),
                   dict(revision_afirmativa(), puede_responder="true"),
                   dict(revision_afirmativa(), evidencias=[{"fragmento_id": "ajeno", "cita": "Texto"}]),
                   dict(revision_afirmativa(), evidencias=[{"fragmento_id": "f", "cita": "No hay opciones."}])]
        for r in errores:
            with self.subTest(r=r), patch.object(revision, "api", return_value={"message": {"content": json.dumps(r)}}):
                with self.assertRaises(ValueError):
                    revision.revisar_abstencion("qwen3.5:4b", "Pregunta", FRAGMENTOS)

    def test_revisor_valido_y_revisor_truncado(self):
        with patch.object(revision, "api", return_value={"message": {"content": json.dumps(revision_afirmativa())}}):
            self.assertTrue(revision.revisar_abstencion("qwen3.5:4b", "Pregunta", FRAGMENTOS)["puede_responder"])
        with patch.object(revision, "api", return_value={"done_reason": "length"}), self.assertRaises(ValueError):
            revision.revisar_abstencion("qwen3.5:4b", "Pregunta", FRAGMENTOS)
