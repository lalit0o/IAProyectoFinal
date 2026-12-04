"""CP-23/24/25: API ASGI aislada y proveedor HTTP local controlado, sin modelos."""
import argparse
import hashlib
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread
from time import perf_counter, sleep
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient
from Backend import chat
from final_docker.ChatbotRAG import comparar_generacion as g
from Pruebas.ejecutar_bateria_ampliada_rag import huellas, guardar

FALLOS = [('utf8_generacion', 502), ('json_generacion', 502), ('estructura_generacion', 502),
          ('http_500', 503), ('timeout_generacion', 504), ('timeout_revision', 504),
          ('utf8_revision', 502), ('json_revision', 502), ('rechazo_revision', 502)]
MARCA = 'SECRETO_PRUEBA_NO_PUBLICAR'
FUENTE = {'id': 'fixture', 'fuente_id': 'prueba_aislada', 'seccion': 'Prueba',
          'texto': 'Texto de prueba.', 'titulo': 'Fuente sintética de contrato',
          'institucion': 'Pruebas aisladas', 'url': 'https://example.org/fixture'}


class Contexto:
    categoria = 'Caries'

    def buscar(self, pregunta):
        return [dict(FUENTE)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--salida', type=Path, required=True)
    a = parser.parse_args()
    if a.salida.exists():
        parser.error('Usa un archivo nuevo')
    estado = {'modo': 'correcto', 'llamadas': 0}

    class Proveedor(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_POST(self):
            entrada = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            revision = 'respaldada' in entrada['format']['properties']
            modo = estado['modo']
            estado['llamadas'] += 1
            etapa = 'revision' if revision else 'generacion'
            status = 200
            if modo == 'timeout_' + etapa:
                sleep(.25)
            if modo == 'utf8_' + etapa:
                cuerpo = b'{"message":"\xff"}'  # Byte inválido en UTF-8, sin BOM.
            elif modo == 'json_' + etapa:
                cuerpo = json.dumps({'message': {'content': '{'}}).encode() if revision else b'{'
            elif modo == 'estructura_generacion' and not revision:
                cuerpo = b'[]'
            elif modo == 'http_500':
                status, cuerpo = 500, MARCA.encode()
            else:
                contenido = ({'respaldada': modo != 'rechazo_revision',
                              'motivos': [MARCA] if modo == 'rechazo_revision' else []} if revision else
                             {'respuesta': 'Texto de prueba.', 'informacion_suficiente': True,
                              'evidencias': [{'fragmento_id': 'fixture', 'cita': 'Texto de prueba.'}]})
                cuerpo = json.dumps({'message': {'content': json.dumps(contenido)}, 'done_reason': 'stop'}).encode()
            try:
                self.send_response(status)
                self.send_header('Content-Type', 'application/json')
                self.send_header('Content-Length', str(len(cuerpo)))
                self.end_headers()
                self.wfile.write(cuerpo)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
                pass  # El cliente debe abandonar los escenarios de timeout.

    servidor = ThreadingHTTPServer(('127.0.0.1', 0), Proveedor)
    hilo = Thread(target=servidor.serve_forever, daemon=True)
    hilo.start()
    app = FastAPI()
    app.include_router(chat.router)
    original = chat.ejecutar_rag

    def ejecutar(pregunta, categoria):
        with g.limite_consulta(.08 if estado['modo'].startswith('timeout_') else 5):
            return original(pregunta, categoria)

    d = {'estado': 'en_curso', 'fecha_utc': datetime.now(timezone.utc).isoformat(),
         'version_arnes': 2, 'sha256_arnes': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
         'alcance': 'API ASGI aislada, buscador y proveedor sintéticos; transporte HTTP real local. Sin Ollama, E5, frontend, imágenes ni validación clínica.',
         'huellas_inicio': huellas(), 'casos_congelados': FALLOS, 'pruebas': []}
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with a.salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    try:
        with patch.object(g, 'API', f'http://127.0.0.1:{servidor.server_port}/api'), \
                patch.object(chat, '_buscador', Contexto()), patch.object(chat, 'ejecutar_rag', ejecutar), \
                patch.object(chat.logger, 'exception'), TestClient(app) as cliente:
            for modo, esperado in [('correcto', 200)] + [(m, e) for fallo in FALLOS for m, e in (fallo, ('correcto', 200))]:
                estado.update(modo=modo, llamadas=0)
                inicio = perf_counter()
                r = cliente.post('/chat/', json={'pregunta': 'Explica el texto de prueba.', 'categoria_modelo': 'Caries'})
                bloqueado = chat._lock.locked()
                problemas = []
                if r.status_code != esperado:
                    problemas.append('status_inesperado')
                if bloqueado:
                    problemas.append('bloqueo_retenido')
                if MARCA in r.text:
                    problemas.append('detalle_privado_publicado')
                if esperado == 200 and (r.json().get('respuesta') != 'Texto de prueba.' or not r.json().get('evidencias')):
                    problemas.append('recuperacion_sin_respaldo')
                if modo == 'rechazo_revision' and estado['llamadas'] != 2:
                    problemas.append('rechazo_reintentado')
                if modo == 'json_revision' and estado['llamadas'] != 3:
                    problemas.append('reintento_no_acotado')
                d['pruebas'].append({'modo': modo, 'esperado': esperado, 'status': r.status_code,
                    'publica': r.json(), 'llamadas_proveedor': estado['llamadas'], 'bloqueo_liberado': not bloqueado,
                    'segundos': perf_counter()-inicio, 'problemas': problemas, 'aprobado': not problemas})
                guardar(a.salida, d)
                print(modo, r.status_code, 'OK' if not problemas else problemas, flush=True)
    finally:
        servidor.shutdown()
        servidor.server_close()
        hilo.join(timeout=2)
    d.update(estado='completa', huellas_fin=huellas(), resumen={'controles': len(d['pruebas']),
             'satisfactorios': sum(p['aprobado'] for p in d['pruebas'])})
    d['linea_base_estable'] = d['huellas_inicio'] == d['huellas_fin']
    guardar(a.salida, d)
    return int(d['resumen']['satisfactorios'] != len(d['pruebas']))


if __name__ == '__main__':
    raise SystemExit(main())
