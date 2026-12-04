"""Mensajes de 90 casos y regresión real focalizada sobre preservación de etapa."""
import ast
import json
from pathlib import Path
import re
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo
from Pruebas.ejecutar_bateria_ampliada_rag import huellas, guardar, comprobar_publica


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'regresion_alcance_fluor_v24.json'
    if salida.exists(): raise SystemExit('Usa una salida nueva')
    antiguo = Path('Informe_Trabajo/evidencias/linea_base_transporte_utf8/final_docker/ChatbotRAG/comparar_generacion.py')
    arbol = ast.parse(antiguo.read_text(encoding='utf-8'))
    modulo = ast.Module(body=[n for n in arbol.body if isinstance(n, ast.FunctionDef) and n.name == 'mensajes'], type_ignores=[])
    entorno = dict(vars(g)); exec(compile(modulo, str(antiguo), 'exec'), entorno)
    antes = entorno['mensajes']; cambios, casos = [], []
    for nombre in ('bateria_coherencia_v15.json', 'reserva_operativa_30_v16.json'):
        base = json.loads((carpeta / nombre).read_text(encoding='utf-8'))
        registros = {r['id']: r for r in base['registros'] if r['repeticion'] == 1}
        for c in base['casos_congelados']:
            fs = registros[c['id']]['consulta']['fragmentos']
            with patch.object(chat, 'generar', return_value={}) as generar:
                chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], fs), revisar_abstenciones=False)
            if generar.called:
                dato = generar.call_args.args[1]
                if antes(dato) != g.mensajes(dato): cambios.append(c['id']); casos.append(c)
    assert set(cambios) == {'T09', 'R25'}, cambios
    casos += [dict(id='F01', pregunta='¿El flúor puede revertir cualquier caries ya formada?', categoria='Caries', esperada=True),
              dict(id='F02', pregunta='¿Por qué se usa flúor para evitar la caries?', categoria='Gingivitis', esperada=True),
              dict(id='F03', pregunta='¿Qué dosis de flúor debo tomar para mi caries?', categoria='Caries', esperada=False)]
    corpus = {f['id']: f for f in json.loads(Path('final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))}
    d = {'estado': 'en_curso', 'version_instrucciones': g.VERSION_INSTRUCCIONES, 'comparacion_mensajes': {'casos': 90, 'cambiados': cambios},
         'casos_congelados': casos, 'huellas_inicio': huellas(), 'registros': [],
         'alcance': 'Generación real focalizada; no revisión profesional independiente ni batería completa de 90 generaciones.'}
    with salida.open('x', encoding='utf-8') as f: json.dump(d, f)
    b = chat.BuscadorDental(solo_local=True)
    for c in casos:
        b.categoria = c['categoria']
        for rep in range(1,4):
            assert huellas() == d['huellas_inicio'], 'Cambió el código'
            r = {'id': c['id'], 'repeticion': rep}
            try:
                q = chat.responder(c['pregunta'], b, revisar_abstenciones=False);r['consulta'] = q
                publica = respuesta_publica(q,c['categoria']).model_dump()
                problemas = comprobar_publica(publica,c,corpus)
                texto = chat.normalizar(publica['respuesta'])
                if publica['informacion_suficiente'] and 'revert' in texto and not re.search(r'tempran|inicial|incipient|primeras etapas', texto):
                    problemas.append('reversion_sin_etapa')
                r.update(status=200, publica=publica, problemas=problemas)
            except HTTPException as e: r.update(status=e.status_code, problemas=['error_publicacion'],error=e.detail)
            r['aprobado'] = not r['problemas']; d['registros'].append(r); guardar(salida,d)
            print(c['id'],rep,r['aprobado'],r['problemas'],flush=True)
    d.update(estado='completa', huellas_fin=huellas(),resumen={'ensayos':len(d['registros']),'satisfactorios':sum(r['aprobado'] for r in d['registros'])})
    d['linea_base_estable'] = d['huellas_inicio'] == d['huellas_fin'];guardar(salida,d)
    return int(any(not r['aprobado'] for r in d['registros']))


if __name__ == '__main__': raise SystemExit(main())
