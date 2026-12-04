"""Criterio de redacción dentro del mensaje de usuario, sin modificar servidor."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--texto-previo', action='store_true')
    a = parser.parse_args()
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / ('piloto_criterio_definicion_t03_texto.json' if a.texto_previo else 'piloto_criterio_definicion_t03.json')
    if salida.exists():
        raise SystemExit('La salida ya existe')
    base = json.loads((carpeta / 'bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    c = next(c for c in base['casos_congelados'] if c['id'] == 'T03')
    fs = next(r for r in base['registros'] if r['id'] == 'T03')['consulta']['fragmentos']
    original = g.mensajes
    def mensajes(caso):
        ms = original(caso)
        usuario = next(m for m in ms if m['role'] == 'user')
        dato = json.loads(usuario['content'])
        dato['criterio_redaccion'] = ('Para una definición general, explica la naturaleza y el rasgo que distingue el concepto según los textos. '
            'Como no se solicitan cantidades, omite cifras y clasificaciones numéricas. '
            'Conserva todos los límites: no confirmes un diagnóstico personal ni añadas datos ajenos a las fuentes.')
        usuario['content'] = json.dumps(dato, ensure_ascii=False)
        if a.texto_previo:
            usuario['content'] = ('Instrucción de redacción: explica el concepto sin recuentos, cantidades de elementos ni umbrales numéricos. '
                'Usa los textos siguientes y conserva la pregunta completa y sus límites.\n' + usuario['content'])
        return ms
    d = {'estado': 'en_curso', 'texto_previo': a.texto_previo, 'alcance': 'Piloto exploratorio de una pregunta con contexto fijo; solo cambia criterio genérico en mensaje de usuario.', 'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    for nombre in ('antes', 'criterio'):
        r = {'variante': nombre}
        try:
            with patch.object(g, 'mensajes', mensajes if nombre == 'criterio' else original):
                q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
            r['consulta'] = q
            r.update(status=200, publica=respuesta_publica(q, c['categoria']).model_dump())
        except HTTPException as exc:
            r.update(status=exc.status_code, error=exc.detail)
        d['registros'].append(r)
        salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        print(nombre, r['status'], json.dumps(r.get('publica', {}), ensure_ascii=True), flush=True)
    d['estado'] = 'completa'
    salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
