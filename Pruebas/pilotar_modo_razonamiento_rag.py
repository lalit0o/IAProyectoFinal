"""Compara el modo nativo de generación sin guardar trazas de razonamiento."""
import json
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'piloto_modo_nativo_t03.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    base = json.loads((carpeta / 'bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    casos = {c['id']: c for c in base['casos_congelados']}
    registros = {r['id']: r for r in base['registros'] if r['repeticion'] == 1}
    original = chat.generar
    datos = {'estado': 'en_curso', 'modelo': chat.MODELO_RESPUESTA,
             'alcance': 'Piloto fijo local; dos modos, mismo presupuesto 2048. Sin trazas ni cambios de servidor.',
             'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(datos, f)
    for id in ('T03', 'I15', 'C06'):
        c = casos[id]
        fs = registros[id]['consulta']['fragmentos']
        for modo in (False, True):
            def generar(modelo, caso, **kwargs):
                kwargs['razonamiento'] = modo
                kwargs['opciones'] = {**kwargs.get('opciones', {}), 'num_predict': 2048}
                return original(modelo, caso, **kwargs)
            r = {'id': id, 'modo': modo, 'repeticion': 1}
            try:
                with patch.object(chat, 'generar', generar):
                    q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
                publica = respuesta_publica(q, c['categoria']).model_dump()
                r.update(status=200, consulta=q, publica=publica,
                         coincide=publica['informacion_suficiente'] == c['esperada'])
            except HTTPException as e:
                r.update(status=e.status_code, error=e.detail, coincide=False)
            except Exception as e:
                r.update(status=None, error=f'{type(e).__name__}: {e}', coincide=False)
            datos['registros'].append(r)
            salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')
            print(id, modo, r['status'], r.get('publica', {}).get('respuesta', r.get('error')), flush=True)
    datos['estado'] = 'completa'
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
