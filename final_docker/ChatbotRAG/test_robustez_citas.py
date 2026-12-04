"""Pruebas de límites de restauración de citas sin ejecutar modelos."""
import json
import unittest
from unittest.mock import patch

import comparar_generacion as generacion
import chat_terminal as flujo


class CitasRobustezTest(unittest.TestCase):
    def setUp(self):
        self.texto = "El daño puede detenerse.\n\nLa fuente no confirma un caso individual."
        self.fragmento = {"id": "f1", "texto": self.texto, "seccion": "Concepto", "url": "https://example.org/fuente"}

    def candidata(self, cita):
        return {"informacion_suficiente": True, "respuesta": "El daño puede detenerse.",
                "evidencias": [{"fragmento_id": "f1", "cita": cita}]}

    def test_restauracion_resiste_espacios_y_saltos_unicode_sin_tocar_la_fuente(self):
        for separador in (" ", "\t", "\r\n", "\u00a0", "\u2003", " \n\t "):
            with self.subTest(separador=repr(separador)):
                cita = self.texto.replace("\n\n", separador)
                restaurada, ajustes = generacion.restaurar_espacios_citas(self.candidata(cita), [self.fragmento])
                self.assertEqual(restaurada["evidencias"][0]["cita"], self.texto)
                self.assertEqual(generacion.validar_respuesta(restaurada, [self.fragmento]), [])
                self.assertEqual(self.fragmento["texto"], self.texto)
                self.assertEqual(len(ajustes), 1)

    def test_no_acepta_negacion_alterada_palabras_reordenadas_ni_homoglifos(self):
        citas = ["El daño siempre puede detenerse.",
                 "La fuente confirma un caso individual.",
                 "Puede el daño detenerse.",
                 "El dañο puede detenerse.",  # Omicron griego, no letra o.
                 "El daño puede detenerse. … La fuente no confirma un caso individual.",
                 "El daño puede detenerse. La fuente confirma un caso individual."]
        for cita in citas:
            with self.subTest(cita=cita):
                restaurada, ajustes = generacion.restaurar_espacios_citas(self.candidata(cita), [self.fragmento])
                self.assertEqual(ajustes, [])
                self.assertTrue(generacion.validar_respuesta(restaurada, [self.fragmento]))

    def test_una_cita_restaurable_no_oculta_otra_inventada(self):
        respuesta = self.candidata(self.texto.replace("\n\n", " "))
        respuesta["evidencias"].append({"fragmento_id": "f1", "cita": "La lesión siempre se cura."})
        restaurada, ajustes = generacion.restaurar_espacios_citas(respuesta, [self.fragmento])
        self.assertEqual(len(ajustes), 1)
        self.assertTrue(generacion.validar_respuesta(restaurada, [self.fragmento]))

    def test_citas_del_esquema_de_reintento_son_literales_y_no_vienen_del_intento_invalido(self):
        otro = {"id": "f2", "texto": "Un encabezado:\nUna oración distinta.\n- Otro pasaje literal."}
        caso = {"fragmentos": [self.fragmento, otro], "correccion_formato": ["Cita inexistente"],
                "intento_anterior_invalido": self.candidata("Texto inventado por el proveedor")}
        esquema = generacion.esquema_generacion(caso)
        por_id = {f["id"]: f["texto"] for f in caso["fragmentos"]}
        for opcion in esquema["properties"]["evidencias"]["items"]["oneOf"]:
            id = opcion["properties"]["fragmento_id"]["enum"][0]
            for cita in opcion["properties"]["cita"]["enum"]:
                self.assertIn(cita, por_id[id])
                self.assertNotIn("Texto inventado", cita)
                self.assertNotEqual(cita, "Un encabezado:")
        self.assertNotIn("oneOf", generacion.ESQUEMA["properties"]["evidencias"]["items"])

    def test_proveedor_que_ignora_esquema_sigue_bloqueado_por_validacion(self):
        respuesta = self.candidata("Texto inventado por el proveedor")
        caso = {"id": "qa", "pregunta": "Pregunta", "categoria_modelo": "Caries", "fragmentos": [self.fragmento],
                "correccion_formato": ["Cita inexistente"], "intento_anterior_invalido": respuesta}
        with patch.object(generacion, "api", return_value={"message": {"content": json.dumps(respuesta)}}):
            resultado = generacion.generar("qwen3.5:4b", caso)
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertTrue(resultado["problemas_formato"])

    def test_cita_restaurada_no_elude_la_segunda_revision(self):
        fragmento = self.fragmento
        class Buscador:
            categoria = "Caries"
            def buscar(self, pregunta):
                return [fragmento]

        salida = {"message": {"content": json.dumps(self.candidata(self.texto.replace("\n\n", " ")))}}
        with patch.object(generacion, "api", return_value=salida), patch.object(
                flujo, "revisar_respaldo", return_value={"respaldada": False, "motivos": ["No responde al caso"]}) as revisar:
            resultado = flujo.responder("¿Qué significa esta información?", Buscador())["resultado"]
        self.assertEqual(revisar.call_count, 1)
        respuesta_revisada = revisar.call_args.args[2]
        self.assertEqual(respuesta_revisada["evidencias"][0]["cita"], self.texto)
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["fuentes_enlaces"], [])

    def test_cita_restaurada_no_hace_publica_generacion_truncada(self):
        salida = {"message": {"content": json.dumps(self.candidata(self.texto.replace("\n\n", " ")))},
                  "done_reason": "length"}
        caso = {"id": "qa", "pregunta": "¿Qué es?", "categoria_modelo": "Caries", "fragmentos": [self.fragmento]}
        with patch.object(generacion, "api", return_value=salida):
            resultado = generacion.generar("qwen3.5:4b", caso)
        self.assertTrue(resultado["ajustes_espacios_citas"])
        self.assertIsNone(resultado["respuesta_validada"])
        self.assertEqual(resultado["fuentes_enlaces"], [])


if __name__ == "__main__":
    unittest.main()
