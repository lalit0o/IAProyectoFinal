"""Comparación de mensajes reales sin LLM: integración versus código archivado."""
import ast
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo
from Pruebas.criterio_definicion_candidato import con_criterio


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'invariancia_mensajes_definiciones_v23.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    archivo = Path('Informe_Trabajo/evidencias/reserva_operativa_30_v16_guardia2/final_docker/ChatbotRAG/comparar_generacion.py')
    arbol = ast.parse(archivo.read_text(encoding='utf-8'))
    fn = ast.Module(body=[n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == 'mensajes'], type_ignores=[])
    entorno = dict(vars(g))
    exec(compile(fn, str(archivo), 'exec'), entorno)
    anterior = entorno['mensajes']
    registros = []
    for nombre in ('bateria_coherencia_v15.json', 'reserva_operativa_30_v16.json'):
        base = json.loads((carpeta / nombre).read_text(encoding='utf-8'))
        consultas = {r['id']: r['consulta'] for r in base['registros'] if r['repeticion'] == 1}
        for c in base['casos_congelados']:
            fs = consultas[c['id']]['fragmentos']
            with patch.object(chat, 'generar', return_value={}) as generar:
                chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
            r = {'id': c['id'], 'guardia_previa': not generar.called}
            if generar.called:
                caso = generar.call_args.args[1]
                antes, despues = anterior(caso), g.mensajes(caso)
                r.update(cambio=antes != despues, coincide_con_piloto=despues == con_criterio(anterior, caso),
                         sha256_antes=hashlib.sha256(json.dumps(antes, ensure_ascii=False).encode()).hexdigest(),
                         sha256_despues=hashlib.sha256(json.dumps(despues, ensure_ascii=False).encode()).hexdigest())
                assert r['coincide_con_piloto'], c['id']
            registros.append(r)
    cambios = [r['id'] for r in registros if r.get('cambio')]
    assert set(cambios) == {'I06', 'I13', 'T03'}, cambios
    d = {'alcance': '90 preguntas; mensajes construidos por el flujo real con contextos archivados. Sin generación. No prueba clínica.',
         'cambiados': cambios, 'registros': registros}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=2)
    print(json.dumps({'comparados': len(registros), 'cambiados': cambios, 'integracion_identica_al_piloto': True}))


if __name__ == '__main__':
    main()
