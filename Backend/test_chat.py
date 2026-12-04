"""Contrato del chat y rechazo de salidas sin respaldo, sin llamar al LLM."""
import unittest
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from Backend import chat


def informe(suficiente=True):
    fragmento = {"id": "f1", "texto": "Texto literal de prueba.", "fuente_id": "fuente1",
                 "titulo": "Documento de prueba", "institucion": "Institución de prueba",
                 "url": "https://example.org/fuente"}
    return {"fragmentos": [fragmento], "resultado": {
        "texto_original": "SALIDA INTERNA NO PUBLICABLE",
        "respuesta_validada": {"respuesta": "Explicación validada." if suficiente else "No sé.",
                               "informacion_suficiente": suficiente,
                               "evidencias": [{"fragmento_id": "f1", "cita": fragmento["texto"]}] if suficiente else []},
        "verificacion_respaldo": {"respaldada": True},
    }}


class ChatTest(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(chat.router)
        self.cliente = TestClient(app)

    def enviar(self, **datos):
        return self.cliente.post('/chat/', json={"pregunta": "¿Qué significa?", "categoria_modelo": "Caries", **datos})

    def test_json_invalido_del_proveedor_devuelve_502_y_libera_bloqueo(self):
        with patch.object(chat, 'ejecutar_rag', side_effect=chat.RespuestaOllamaInvalida("respuesta corrupta")):
            r = self.enviar()
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("breve", r.json()["detail"])
        self.assertFalse(chat._lock.locked())

    def test_presupuesto_agotado_devuelve_504_y_libera_bloqueo(self):
        with patch.object(chat, 'ejecutar_rag', side_effect=TimeoutError("tiempo agotado")):
            r = self.enviar()
        self.assertEqual(r.status_code, 504)
        self.assertFalse(chat._lock.locked())

    def test_la_carga_inicial_consume_el_presupuesto_de_la_ruta(self):
        import io
        from final_docker.ChatbotRAG import comparar_generacion as generacion
        reloj = [0]

        def carga_y_respuesta(*args):
            reloj[0] = 70
            # El límite interno de responder no debe reiniciar los 600 segundos.
            with generacion.limite_consulta(600):
                generacion.api('/chat', {})
            return informe(False)

        with patch.object(generacion, 'monotonic', side_effect=lambda: reloj[0]), \
                patch.object(generacion, 'urlopen', return_value=io.BytesIO(b'{}')) as abrir, \
                patch.object(chat, 'ejecutar_rag', side_effect=carga_y_respuesta):
            r = self.enviar()
        self.assertEqual(r.status_code, 200)
        self.assertEqual(abrir.call_args.kwargs['timeout'], 530)

    def test_solo_publica_respuesta_validada_y_fuentes_del_corpus(self):
        with patch.object(chat, 'ejecutar_rag', return_value=informe()) as ejecutar:
            r = self.enviar(categoria_modelo='Ulcers')
        self.assertEqual(r.status_code, 200)
        ejecutar.assert_called_once_with('¿Qué significa?', 'Mouth Ulcer')
        self.assertEqual(r.json()['fuentes'][0]['url'], 'https://example.org/fuente')
        self.assertNotIn('SALIDA INTERNA', r.text)

    def test_rechaza_entrada_invalida_antes_de_llamar_rag(self):
        for datos in ({'pregunta': '  '}, {'pregunta': 'a' * 2001},
                      {'categoria_modelo': 'inventada'}, {'imagen': 'bytes'}):
            with self.subTest(datos=datos), patch.object(chat, 'ejecutar_rag') as ejecutar:
                self.assertEqual(self.enviar(**datos).status_code, 422)
                ejecutar.assert_not_called()

    def test_no_expone_generacion_sin_validar(self):
        dato = informe()
        dato['resultado']['respuesta_validada'] = None
        with patch.object(chat, 'ejecutar_rag', return_value=dato):
            r = self.enviar()
        self.assertEqual(r.status_code, 502)
        self.assertNotIn('SALIDA INTERNA', r.text)
        self.assertIn('citas', r.json()['detail'])
        self.assertNotIn('información suficiente', r.text)

    def test_exige_cita_literal_y_segunda_revision(self):
        for cambiar in ('cita', 'revision'):
            dato = informe()
            if cambiar == 'cita':
                dato['resultado']['respuesta_validada']['evidencias'][0]['cita'] = 'Cita inventada'
            else:
                dato['resultado']['verificacion_respaldo'] = {'respaldada': False}
            with self.subTest(cambiar=cambiar), patch.object(chat, 'ejecutar_rag', return_value=dato):
                self.assertEqual(self.enviar().status_code, 502)

    def test_distingue_bloqueo_de_respaldo_de_error_de_citas(self):
        dato = informe()
        dato['resultado']['respuesta_validada'] = None
        dato['resultado']['verificacion_respaldo'] = {'respaldada': False}
        with patch.object(chat, 'ejecutar_rag', return_value=dato):
            r = self.enviar()
        self.assertEqual(r.status_code, 502)
        self.assertIn('revisión de respaldo', r.json()['detail'])
        dato['resultado'].pop('verificacion_respaldo')
        dato['resultado']['problemas_formato'] = ['No se pudo verificar el respaldo: JSON inválido']
        with patch.object(chat, 'ejecutar_rag', return_value=dato):
            r = self.enviar()
        self.assertIn('completar la revisión', r.json()['detail'])

    def test_abstencion_sin_fuentes_ni_explicacion_alternativa(self):
        with patch.object(chat, 'ejecutar_rag', return_value=informe(False)):
            r = self.enviar()
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['informacion_suficiente'])
        self.assertEqual(r.json()['fuentes'], [])
        self.assertEqual(r.json()['evidencias'], [])
        self.assertIn('información suficiente', r.json()['respuesta'])

    def test_diagnostico_personal_aclara_el_limite_sin_atribuir_falta_de_fuentes(self):
        dato = informe(False)
        dato['resultado']['motivo_abstencion'] = 'diagnostico_personal'
        with patch.object(chat, 'ejecutar_rag', return_value=dato):
            r = self.enviar(pregunta='Que es lo que tengo', categoria_modelo='Gingivitis')
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()['informacion_suficiente'])
        self.assertIn('No puedo confirmar', r.json()['respuesta'])
        self.assertEqual(r.json()['fuentes'], [])

    def test_indisponibilidad_no_filtra_errores_internos_y_libera_bloqueo(self):
        with patch.object(chat, 'ejecutar_rag', side_effect=RuntimeError('detalle privado')):
            r = self.enviar()
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('detalle privado', r.text)
        with patch.object(chat, 'ejecutar_rag', return_value=informe()):
            self.assertEqual(self.enviar().status_code, 200)

    def test_peticion_concurrente_no_cambia_categoria(self):
        chat._lock.acquire()
        try:
            with patch.object(chat, 'ejecutar_rag') as ejecutar:
                self.assertEqual(self.enviar().status_code, 429)
                ejecutar.assert_not_called()
        finally:
            chat._lock.release()

    def test_indice_reutilizado_actualiza_categoria_en_cada_consulta(self):
        from final_docker.ChatbotRAG import chat_terminal
        with patch.object(chat, '_buscador', None), patch.object(chat_terminal, 'BuscadorDental') as crear, \
                patch.object(chat_terminal, 'responder', return_value={}) as responder:
            chat.ejecutar_rag('primera', 'Caries')
            self.assertEqual(crear.return_value.categoria, 'Caries')
            chat.ejecutar_rag('segunda', 'Gingivitis')
            self.assertEqual(crear.return_value.categoria, 'Gingivitis')
            crear.assert_called_once_with(solo_local=True)
            self.assertEqual(responder.call_count, 2)


if __name__ == '__main__':
    unittest.main()
