"""Compara recuperación real sin LLM entre funciones archivadas y candidatas."""
import ast
import json
from pathlib import Path
from unittest.mock import patch

from final_docker.ChatbotRAG import chat_terminal as chat


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'comparacion_contextos_v15_v16.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    fuente = Path('Informe_Trabajo/evidencias/reserva_operativa_30_v15_guardia2/final_docker/ChatbotRAG/chat_terminal.py')
    arbol = ast.parse(fuente.read_text(encoding='utf-8'))
    nombres = {'intenciones_busqueda', 'consulta_etapa_temprana'}
    funciones = ast.Module(body=[n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name in nombres], type_ignores=[])
    entorno = dict(vars(chat))
    exec(compile(funciones, str(fuente), 'exec'), entorno)
    base = json.loads((carpeta / 'bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    reserva = json.loads((carpeta / 'reserva_operativa_30_v1.json').read_text(encoding='utf-8'))
    buscador = chat.BuscadorDental(solo_local=True)
    registros = []
    for c in base['casos_congelados'] + reserva['casos_congelados']:
        buscador.categoria = c['categoria']
        q = chat.pregunta_educativa(c['pregunta'], c['categoria'])
        with patch.object(chat, 'intenciones_busqueda', entorno['intenciones_busqueda']), patch.object(chat, 'consulta_etapa_temprana', entorno['consulta_etapa_temprana']):
            antes = buscador.buscar(q)
        despues = buscador.buscar(q)
        a = [f['id'] for f in antes]
        d = [f['id'] for f in despues]
        registros.append({'id': c['id'], 'antes': a, 'despues': d, 'cambio': a != d})
    datos = {'alcance': 'Recuperación E5 real; no generación ni validación clínica.', 'registros': registros,
             'cambiados': [r['id'] for r in registros if r['cambio']]}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    print(json.dumps({'comparados': len(registros), 'cambiados': datos['cambiados']}), flush=True)


if __name__ == '__main__':
    main()
