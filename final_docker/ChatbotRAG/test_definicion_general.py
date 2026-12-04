"""El criterio de definición conserva datos y no altera otras solicitudes."""
import json
import unittest
import comparar_generacion as g


class DefinicionGeneralTest(unittest.TestCase):
    def test_criterio_de_etapa_preserva_los_datos_y_el_mensaje_sin_bandera(self):
        caso = self.caso()
        antes = g.mensajes(caso)
        despues = g.mensajes({**caso, 'preservar_etapa': True})
        self.assertEqual(despues[0], antes[0])
        self.assertEqual(despues[1]['content'], g.PREFIJO_ETAPA + antes[1]['content'])
        self.assertEqual(g.mensajes({**caso, 'preservar_etapa': False}), antes)

    def caso(self):
        return {'pregunta': '¿Qué es un término?', 'categoria_modelo': 'Hypodontia',
                'fragmentos': [{'id': 'original', 'seccion': 'Definición', 'texto': 'Pasaje original sin cambios.'}]}

    def test_el_prefijo_conserva_pregunta_y_pasajes_originales(self):
        caso = self.caso()
        ms = g.mensajes({**caso, 'definicion_general': True})
        usuario = next(m['content'] for m in ms if m['role'] == 'user')
        self.assertTrue(usuario.startswith(g.PREFIJO_DEFINICION))
        datos = json.loads(usuario[len(g.PREFIJO_DEFINICION):])
        self.assertEqual(datos['pregunta'], caso['pregunta'])
        self.assertEqual(datos['fragmentos'], caso['fragmentos'])

    def test_una_solicitud_sin_la_bandera_conserva_sus_mensajes(self):
        caso = self.caso()
        self.assertEqual(g.mensajes(caso), g.mensajes({**caso, 'definicion_general': False}))

    def test_la_explicacion_del_resultado_conserva_su_aviso(self):
        caso = {**self.caso(), 'explicacion_general_resultado': True}
        self.assertEqual(g.mensajes(caso), g.mensajes({**caso, 'definicion_general': True}))
        self.assertEqual(g.mensajes(caso)[0]['content'], g.INSTRUCCIONES_RESULTADO)


if __name__ == '__main__':
    unittest.main()
