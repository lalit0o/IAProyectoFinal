"""Ejecuta casos independientes diseñados por agentes, uno a la vez.

--entradas acepta uno o más JSON de casos. Los informes nunca se sobrescriben.
La coincidencia de suficiencia no mide fidelidad clínica: requiere inspección.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from chat_terminal import BuscadorDental, VERSION_BUSQUEDA, responder
from comparar_generacion import VERSION_INSTRUCCIONES, VERSION_VALIDACION, guardar
from verificar_respaldo import VERSION_VERIFICADOR


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--entradas', type=Path, nargs='+', required=True)
    parser.add_argument('--salida', type=Path, required=True)
    parser.add_argument('--ids', nargs='+')
    parser.add_argument('--repeticiones', type=int, default=1)
    args = parser.parse_args()
    if args.salida.exists():
        raise SystemExit(f'Se conserva el informe existente: {args.salida}')
    if not 1 <= args.repeticiones <= 3:
        parser.error('Usa entre una y tres repeticiones.')
    carpeta = Path(__file__).resolve().parent
    casos = []
    for ruta in args.entradas:
        datos = json.loads(ruta.read_text(encoding='utf-8'))
        casos.extend([{**c, 'archivo_diseno': str(ruta)} for c in datos])
    ids = [c['id'] for c in casos]
    if len(ids) != len(set(ids)):
        raise SystemExit('Los IDs de casos deben ser únicos.')
    if args.ids:
        if set(args.ids) - set(ids):
            raise SystemExit('Hay IDs solicitados que no existen en las entradas.')
        casos = [c for c in casos if c['id'] in args.ids]
    informe = {
        'inicio_utc': datetime.now(timezone.utc).isoformat(),
        'version_busqueda': VERSION_BUSQUEDA, 'version_instrucciones': VERSION_INSTRUCCIONES,
        'version_validacion': VERSION_VALIDACION, 'version_verificador': VERSION_VERIFICADOR,
        'sha256_corpus': hashlib.sha256((carpeta/'fragmentos/corpus_dental.json').read_bytes()).hexdigest(),
        'sha256_codigo': {nombre: hashlib.sha256((carpeta/nombre).read_bytes()).hexdigest()
                          for nombre in ('chat_terminal.py', 'comparar_generacion.py', 'verificar_respaldo.py')},
        'disenos': {str(ruta): hashlib.sha256(ruta.read_bytes()).hexdigest() for ruta in args.entradas},
        'limites': 'Preguntas diseñadas por agentes, no por pacientes ni muestra independiente. Revisar respuestas y citas.',
        'casos': [],
    }
    buscador = BuscadorDental(solo_local=True)
    for repeticion in range(args.repeticiones):
        for caso in casos:
            buscador.categoria = caso['categoria']
            entrada = {'criterios': caso, 'repeticion': repeticion + 1, 'revision_agente': None}
            try:
                consulta = responder(caso['pregunta'], buscador)
                entrada['consulta'] = consulta
                resultado = consulta['resultado']
                validada = resultado.get('respuesta_validada')
                if validada is not None:
                    estado = 'respuesta' if validada['informacion_suficiente'] else 'abstencion'
                elif resultado.get('verificacion_respaldo', {}).get('respaldada') is False:
                    estado = 'bloqueo_respaldo'
                else:
                    estado = 'error_validacion_o_revision'
                entrada['estado'] = estado
                esperado = caso.get('suficiente')
                entrada['decision_coincide'] = None if esperado is None else (
                    validada is not None and validada['informacion_suficiente'] == esperado)
                if caso.get('relevantes'):
                    entrada['acierto_top3'] = bool({f['id'] for f in consulta['fragmentos']} & set(caso['relevantes']))
                texto = validada['respuesta'] if validada else resultado.get('problemas_formato')
            except Exception as error:
                entrada.update(estado='error_ejecucion', error_tipo=type(error).__name__, error=str(error), decision_coincide=False)
                texto = str(error)
            informe['casos'].append(entrada)
            guardar(args.salida, informe)
            print(caso['id'], entrada['estado'], 'coincide=', entrada['decision_coincide'], texto, flush=True)
    informe['fin_utc'] = datetime.now(timezone.utc).isoformat()
    guardar(args.salida, informe)


if __name__ == '__main__':
    main()
