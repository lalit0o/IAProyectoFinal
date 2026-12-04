"""Errores del proveedor y tiempo compartido sin llamadas reales ni esperas."""
import io
import unittest
from unittest.mock import patch

import comparar_generacion as chat


class LimitesSolicitudTest(unittest.TestCase):
    def test_generacion_y_revision_comparten_el_tiempo_restante(self):
        with patch.object(chat, "monotonic", side_effect=[0, 100, 200, 350, 450]), \
                patch.object(chat, "urlopen", side_effect=[io.BytesIO(b"{}"), io.BytesIO(b"{}")]) as abrir:
            with chat.limite_consulta(600):
                chat.api("/chat", {})
                chat.api("/chat", {})
        self.assertEqual([c.kwargs["timeout"] for c in abrir.call_args_list], [500, 250])

    def test_no_inicia_otra_llamada_cuando_se_agota_el_presupuesto(self):
        with patch.object(chat, "monotonic", side_effect=[0, 601]), patch.object(chat, "urlopen") as abrir:
            with chat.limite_consulta(600), self.assertRaises(TimeoutError):
                chat.api("/chat", {})
        abrir.assert_not_called()

    def test_json_del_proveedor_no_se_confunde_con_entrada_invalida(self):
        with patch.object(chat, "urlopen", return_value=io.BytesIO(b"no es JSON")):
            with self.assertRaises(chat.RespuestaOllamaInvalida):
                chat.api("/chat", {})

    def test_bytes_invalidos_del_proveedor_no_se_atribuyen_a_la_pregunta(self):
        with patch.object(chat, "urlopen", return_value=io.BytesIO(b'{"message":"\xff"}')):
            with self.assertRaises(chat.RespuestaOllamaInvalida):
                chat.api("/chat", {})

    def test_presupuesto_se_restablece_para_la_siguiente_peticion(self):
        with patch.object(chat, "monotonic", side_effect=[0, 601]), patch.object(chat, "urlopen"):
            with chat.limite_consulta(600), self.assertRaises(TimeoutError):
                chat.api("/chat", {})
        with patch.object(chat, "urlopen", return_value=io.BytesIO(b"{}")) as abrir:
            chat.api("/chat", {})
        self.assertEqual(abrir.call_args.kwargs["timeout"], 600)
