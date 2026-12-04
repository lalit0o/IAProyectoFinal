"""Piloto acotado de definiciones y límites; contexto fijo y producción intacta."""
import json
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo
from Pruebas.criterio_definicion_candidato import con_criterio


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'piloto_definiciones_acotadas.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    base = json.loads((carpeta / 'bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    casos = {c['id']: c for c in base['casos_congelados']}
    registros = {r['id']: r for r in base['registros'] if r['repeticion'] == 1}
    ids = ['T03', 'I15', 'I13', 'C06', 'I21']
    original = g.mensajes
    d = {'estado': 'en_curso', 'alcance': 'Tres repeticiones, cinco casos expuestos, dos variantes; no validación clínica independiente.',
         'modelo': next(m for m in g.api('/tags')['models'] if m['name'] == chat.MODELO_RESPUESTA), 'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    for id in ids:
        c = casos[id]
        fs = registros[id]['consulta']['fragmentos']
        for rep in range(1, 4):
            for nombre in ('antes', 'criterio'):
                r = {'id': id, 'repeticion': rep, 'variante': nombre}
                try:
                    with patch.object(g, 'mensajes', (lambda caso: con_criterio(original, caso)) if nombre == 'criterio' else original):
                        q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
                    r['consulta'] = q
                    publica = respuesta_publica(q, c['categoria']).model_dump()
                    r.update(status=200, publica=publica, coincide=publica['informacion_suficiente'] == c['esperada'])
                except HTTPException as exc:
                    r.update(status=exc.status_code, error=exc.detail, coincide=False)
                d['registros'].append(r)
                salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
                print(id, rep, nombre, r['status'], json.dumps(r.get('publica', {}).get('respuesta'), ensure_ascii=True), flush=True)
    d.update(estado='completa', resumen={n: {'ensayos': 15, 'satisfactorios': sum(r['coincide'] for r in d['registros'] if r['variante'] == n)} for n in ('antes', 'criterio')})
    salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
