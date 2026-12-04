"""Regresión real de definiciones en seis temas; sin frontend ni validación clínica."""
from datetime import datetime, timezone
import json
from pathlib import Path
from time import perf_counter

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from Pruebas.ejecutar_bateria_ampliada_rag import comprobar_publica, guardar, huellas

CASOS = [
    ('D01', '¿Qué es la caries?', 'Caries'),
    ('D02', '¿Qué es el sarro?', 'Calculus'),
    ('D03', '¿Qué es la gingivitis?', 'Gingivitis'),
    ('D04', '¿Qué es la hipodoncia?', 'Hypodontia'),
    ('D05', '¿Qué es la pigmentación dental?', 'Tooth Discoloration'),
    ('D06', '¿Qué son las aftas?', 'Mouth Ulcer'),
]


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'definiciones_seis_temas_v23.json'
    if salida.exists():
        raise SystemExit('Usa una salida nueva')
    corpus = {f['id']: f for f in json.loads(Path('final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))}
    casos = [dict(id=id, pregunta=q, categoria=c, esperada=True) for id, q, c in CASOS]
    d = {'estado': 'en_curso', 'fecha_utc': datetime.now(timezone.utc).isoformat(), 'casos_congelados': casos,
         'alcance': 'Regresión de desarrollo: seis definiciones, tres repeticiones, misma expectativa de contrato y citas; evaluación clínica independiente pendiente.',
         'huellas_inicio': huellas(), 'versiones': {'busqueda': chat.VERSION_BUSQUEDA, 'instrucciones': g.VERSION_INSTRUCCIONES},
         'modelo': next(m for m in g.api('/tags')['models'] if m['name'] == chat.MODELO_RESPUESTA), 'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    buscador = chat.BuscadorDental(solo_local=True)
    for c in casos:
        buscador.categoria = c['categoria']
        for rep in range(1, 4):
            if huellas() != d['huellas_inicio']:
                raise SystemExit('Cambió el código; conservar registro parcial')
            r = {'id': c['id'], 'repeticion': rep}
            inicio = perf_counter()
            try:
                q = chat.responder(c['pregunta'], buscador, revisar_abstenciones=False)
                r['consulta'] = q
                publica = respuesta_publica(q, c['categoria']).model_dump()
                r.update(status=200, publica=publica, problemas=comprobar_publica(publica, c, corpus))
            except HTTPException as e:
                r.update(status=e.status_code, error=e.detail, problemas=['error_publicacion'])
            r['segundos'] = perf_counter() - inicio
            r['aprobado_funcional'] = not r['problemas']
            d['registros'].append(r)
            guardar(salida, d)
            print(c['id'], rep, r['aprobado_funcional'], flush=True)
    d.update(estado='completa', huellas_fin=huellas(), resumen={'ensayos': 18, 'satisfactorios': sum(r['aprobado_funcional'] for r in d['registros'])})
    d['linea_base_estable'] = d['huellas_inicio'] == d['huellas_fin']
    guardar(salida, d)
    return int(d['resumen']['satisfactorios'] != 18)


if __name__ == '__main__':
    raise SystemExit(main())
