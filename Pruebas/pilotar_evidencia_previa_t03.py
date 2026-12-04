"""Piloto aislado: generar citas antes de redactar, sin cambiar producción."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida', type=Path, required=True)
    p.add_argument('--ids', nargs='+', default=['T03'])
    p.add_argument('--repeticiones', type=int, default=1)
    a = p.parse_args()
    if a.salida.exists():
        p.error('Usa una salida nueva')
    base = json.loads(Path('final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    casos = {c['id']: c for c in base['casos_congelados']}
    registros = {r['id']: r for r in base['registros'] if r['repeticion'] == 1}
    esquema = deepcopy(g.ESQUEMA)
    evidencia = {**deepcopy(esquema), 'properties': {k: deepcopy(esquema['properties'][k])
                  for k in ('evidencias', 'respuesta', 'informacion_suficiente')}}
    d = {'estado': 'en_curso', 'fecha_utc': datetime.now(timezone.utc).isoformat(),
         'alcance': 'Contextos fijos, producción intacta. Solo cambia orden de propiedades del esquema.',
         'criterio_T03_previo': 'Lectura técnica: mencionar falta de formación/desarrollo sin afirmar diagnóstico personal; no es validación clínica independiente.',
         'modelo': next(m for m in g.api('/tags')['models'] if m['name'] == chat.MODELO_RESPUESTA),
         'opciones': {**g.OPCIONES, 'num_predict': 768}, 'esquemas': {'antes': esquema, 'evidencia_previa': evidencia},
         'registros': []}
    with a.salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    for id in a.ids:
        c = casos[id]
        fs = registros[id]['consulta']['fragmentos']
        for rep in range(1, a.repeticiones + 1):
            for nombre, e in d['esquemas'].items():
                r = {'id': id, 'repeticion': rep, 'variante': nombre}
                try:
                    with patch.object(g, 'ESQUEMA', e):
                        q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
                    r['consulta'] = q
                    publica = respuesta_publica(q, c['categoria']).model_dump()
                    r.update(status=200, publica=publica, coincide=publica['informacion_suficiente'] == c['esperada'])
                except HTTPException as exc:
                    r.update(status=exc.status_code, error=exc.detail, coincide=False)
                d['registros'].append(r)
                a.salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
                print(id, rep, nombre, r['status'], json.dumps(r.get('publica', {}), ensure_ascii=True), flush=True)
    d['estado'] = 'completa'
    a.salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
