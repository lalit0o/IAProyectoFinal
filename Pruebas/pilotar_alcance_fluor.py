"""Piloto de preservación de etapa; no contiene respuestas clínicas fijas."""
import json
from pathlib import Path
from unittest.mock import patch
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo

PREFIJO = ('Instrucción de alcance: conserva las etapas y condiciones de los fragmentos al explicar opciones. '
           'Si una posibilidad se limita al daño inicial o temprano, menciona esa etapa expresamente. '
           'No la presentes como aplicable a cualquier etapa de una enfermedad.\n')


def main():
    salida = Path('final_docker/ChatbotRAG/resultados/piloto_alcance_fluor.json')
    if salida.exists():
        raise SystemExit('Usa salida nueva')
    base = json.loads(Path('final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    c = next(c for c in base['casos_congelados'] if c['id'] == 'T09')
    fs = next(r for r in base['registros'] if r['id'] == 'T09')['consulta']['fragmentos']
    original = g.mensajes
    def mensajes(caso):
        ms = original(caso)
        next(m for m in ms if m['role'] == 'user')['content'] = PREFIJO + next(m for m in ms if m['role'] == 'user')['content']
        return ms
    d = {'estado': 'en_curso', 'criterio_previo': 'Si afirma reversión, conservar etapa inicial/temprana, sin decidir caso individual.',
         'alcance': 'Contexto fijo, mismo modelo y revisores, seis ejecuciones. Producción sin cambios.', 'registros': []}
    with salida.open('x', encoding='utf-8') as f: json.dump(d, f)
    for rep in range(1, 4):
        for nombre in ('antes', 'criterio'):
            with patch.object(g, 'mensajes', mensajes if nombre == 'criterio' else original):
                q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
            p = respuesta_publica(q, c['categoria']).model_dump()
            d['registros'].append({'repeticion': rep, 'variante': nombre, 'consulta': q, 'publica': p})
            salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
            print(rep, nombre, json.dumps(p['respuesta'], ensure_ascii=True), flush=True)
    d['estado'] = 'completa'
    salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
