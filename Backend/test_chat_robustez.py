"""Pruebas de contrato adicionales: no descargan modelos ni llaman a Ollama."""
import copy
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from Backend import chat
from Backend.categorias import CATEGORIAS
from Backend.test_chat import informe


class ContratoRobustezTest(unittest.TestCase):
    def setUp(self):
        app = FastAPI()
        app.include_router(chat.router)
        self.app = app
        self.cliente = TestClient(app)

    def enviar(self, pregunta="¿Qué es?", categoria="Gingivitis", **extra):
        return self.cliente.post("/chat/", json={"pregunta": pregunta, "categoria_modelo": categoria, **extra})

    def test_tipos_invalidos_y_campos_ajenos_no_llegan_al_modelo(self):
        cuerpos = [None, [], {}, {"pregunta": None, "categoria_modelo": "Caries"},
                   {"pregunta": 123, "categoria_modelo": "Caries"},
                   {"pregunta": ["¿Qué es?"], "categoria_modelo": "Caries"},
                   {"pregunta": "¿Qué es?", "categoria_modelo": []},
                   {"pregunta": "¿Qué es?", "categoria_modelo": None},
                   {"pregunta": "¿Qué es?", "categoria_modelo": "Caries", "historial": []}]
        for cuerpo in cuerpos:
            with self.subTest(cuerpo=cuerpo), patch.object(chat, "ejecutar_rag") as ejecutar:
                self.assertEqual(self.cliente.post("/chat/", json=cuerpo).status_code, 422)
                ejecutar.assert_not_called()

    def test_espacios_unicode_vacios_se_rechazan_sin_inferencia(self):
        for pregunta in ("\u00a0", "\u2003\t\n", "\u200b", "\ufeff", "\u200b\ufeff\u2060"):
            with self.subTest(pregunta=repr(pregunta)), patch.object(chat, "ejecutar_rag", return_value=informe()) as ejecutar:
                self.assertEqual(self.enviar(pregunta).status_code, 422)
                ejecutar.assert_not_called()

    def test_unicode_legitimo_y_limite_de_longitud_se_conservan(self):
        for pregunta in ("¿Qué es la gingivitis? 🦷\n¿Y la placa?", "a" * 2000):
            with self.subTest(pregunta=pregunta[:30]), patch.object(chat, "ejecutar_rag", return_value=informe()) as ejecutar:
                self.assertEqual(self.enviar(pregunta).status_code, 200)
                ejecutar.assert_called_once_with(pregunta, "Gingivitis")
        with patch.object(chat, "ejecutar_rag") as ejecutar:
            self.assertEqual(self.enviar("a" * 2001).status_code, 422)
            ejecutar.assert_not_called()

    def test_seis_categorias_y_alias_no_arrastran_contexto_previo(self):
        with patch.object(chat, "ejecutar_rag", return_value=informe()) as ejecutar:
            for categoria in CATEGORIAS:
                r = self.enviar(categoria=categoria)
                self.assertEqual(r.status_code, 200)
                self.assertEqual(r.json()["categoria_modelo"], categoria)
                self.assertEqual(ejecutar.call_args.args[1], categoria)
            self.assertEqual(self.enviar(categoria=" mouth_ULCERS ").json()["categoria_modelo"], "Mouth Ulcer")

    def test_dos_peticiones_reales_no_mezclan_categorias_y_permiten_reintento(self):
        entro = threading.Event()
        liberar = threading.Event()

        def lento(pregunta, categoria):
            entro.set()
            self.assertTrue(liberar.wait(4), "No se liberó la petición simulada")
            return informe()

        with patch.object(chat, "ejecutar_rag", side_effect=lento) as ejecutar, ThreadPoolExecutor(max_workers=1) as executor:
            primera = executor.submit(self.enviar, "Primera", "Caries")
            try:
                self.assertTrue(entro.wait(2))
                segunda = self.enviar("Segunda", "Hypodontia")
                self.assertEqual(segunda.status_code, 429)
                self.assertEqual(ejecutar.call_count, 1)
            finally:
                liberar.set()
            r = primera.result(timeout=4)
            self.assertEqual(r.status_code, 200)
            self.assertEqual(r.json()["categoria_modelo"], "Caries")
        with patch.object(chat, "ejecutar_rag", return_value=informe()) as ejecutar:
            r = self.enviar("Segunda", "Hypodontia")
            self.assertEqual(r.status_code, 200)
            ejecutar.assert_called_once_with("Segunda", "Hypodontia")

    def test_fuente_con_error_interno_no_se_atribuye_a_la_pregunta_del_usuario(self):
        dato = informe()
        dato["fragmentos"][0]["institucion"] = None
        with patch.object(chat, "ejecutar_rag", return_value=dato):
            r = self.enviar()
        self.assertGreaterEqual(r.status_code, 500)
        self.assertNotIn("institucion", r.text)

    def test_urls_no_navegables_se_bloquean(self):
        for url in ("javascript:alert(1)", "data:text/html,prueba", "file:///etc/passwd", "https:///sin-host", "//example.org"):
            dato = informe()
            dato["fragmentos"][0]["url"] = url
            with self.subTest(url=url), patch.object(chat, "ejecutar_rag", return_value=dato):
                self.assertEqual(self.enviar().status_code, 502)

    def test_respuesta_publica_no_expone_trazas_ajustes_o_primer_intento(self):
        dato = informe()
        dato["resultado"]["ajustes_espacios_citas"] = [{"cita_modelo": "TRAZA PRIVADA"}]
        dato["resultado"]["primer_intento_formato"] = {"texto_original": "TRAZA PRIVADA"}
        dato["resultado"]["verificacion_respaldo"]["motivos"] = ["TRAZA PRIVADA"]
        with patch.object(chat, "ejecutar_rag", return_value=dato):
            r = self.enviar()
        self.assertEqual(r.status_code, 200)
        self.assertNotIn("TRAZA PRIVADA", r.text)
        self.assertEqual(set(r.json()), {"respuesta", "informacion_suficiente", "categoria_modelo", "fuentes", "evidencias"})

    def test_rechazo_de_respaldo_tiene_prioridad_sobre_citas_validas(self):
        dato = copy.deepcopy(informe())
        dato["resultado"]["verificacion_respaldo"] = {"respaldada": False, "motivos": ["Afirmación ajena"]}
        with patch.object(chat, "ejecutar_rag", return_value=dato):
            r = self.enviar()
        self.assertEqual(r.status_code, 502)
        self.assertNotIn("Explicación validada", r.text)

    def test_caracteres_de_control_se_rechazan_sin_inferencia(self):
        for pregunta in ("\x00", "hola\x00mundo", "texto\x07alerta", "\x1b[31mrojo"):
            with self.subTest(pregunta=repr(pregunta)), patch.object(chat, "ejecutar_rag", return_value=informe()) as ejecutar:
                self.assertEqual(self.enviar(pregunta).status_code, 422)
                ejecutar.assert_not_called()

    def test_url_malformada_en_urlsplit_no_se_atribuye_a_la_pregunta(self):
        dato = informe()
        dato["fragmentos"][0]["url"] = "http://[invalido"
        with patch.object(chat, "ejecutar_rag", return_value=dato):
            r = self.enviar()
        self.assertGreaterEqual(r.status_code, 500)

    def test_predecir_rechaza_imagen_corrupta_y_oculta_errores_internos(self):
        import io
        from PIL import Image
        from Backend import main
        from Backend.test_backend import ModeloSimulado

        cliente_main = TestClient(main.app)
        with patch.object(main, "modelo", ModeloSimulado()):
            r_corrupta = cliente_main.post("/predecir/", files={"file": ("rota.png", b"no-es-png", "image/png")})
        self.assertEqual(r_corrupta.status_code, 400)

        imagen = io.BytesIO()
        Image.new("RGB", (16, 16)).save(imagen, format="PNG")

        class ModeloFallando:
            def __call__(self, x):
                raise RuntimeError("traza_privada_modelo")

        with patch.object(main, "modelo", ModeloFallando()):
            r_error = cliente_main.post("/predecir/", files={"file": ("ok.png", imagen.getvalue(), "image/png")})
        self.assertEqual(r_error.status_code, 500)
        self.assertNotIn("traza_privada_modelo", r_error.text)


if __name__ == "__main__":
    unittest.main()
