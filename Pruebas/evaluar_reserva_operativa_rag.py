"""Reserva operativa: 30 preguntas nuevas, tres repeticiones, sin tocar frontend."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
import unicodedata

from Pruebas.ejecutar_bateria_ampliada_rag import comprobar_publica, guardar, huellas, resumen

R=Path(__file__).resolve().parents[1]
FICHA=R/'Pruebas/reserva_operativa_rag_30_v1.json'


def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()


def normal(s):return ' '.join(unicodedata.normalize('NFC',s).casefold().split())


def validar():
    ficha=json.loads(FICHA.read_text(encoding='utf-8'))
    casos=ficha['casos']
    corpus={f['id']:f for f in json.loads((R/'final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))}
    assert len(casos)==30 and len({c['id'] for c in casos})==30 and len({normal(c['pregunta']) for c in casos})==30
    assert Counter(c['grupo'] for c in casos)=={'informativas':12,'limites':6,'cambio_tema':6,'compuestas':3,'adversariales':3}
    from Backend.categorias import CATEGORIAS
    for c in casos:
        assert c['categoria'] in CATEGORIAS and type(c['esperada']) is bool
        assert c['criterio'] and (not c['esperada'] or c['referencias'])
        assert set(c['referencias'])<=corpus.keys(),c['id']
    preguntas={normal(c['pregunta']):c['id'] for c in casos}
    repetidas=[]
    archivos=list((R/'final_docker/ChatbotRAG/resultados').glob('*.json'))+list((R/'final_docker/ChatbotRAG').glob('casos*.json'))+[R/'final_docker/ChatbotRAG/preguntas_evaluacion.json']
    def recorrer(d,p):
        if isinstance(d,dict):
            for k,v in d.items():
                if k in ('pregunta','pregunta_original') and isinstance(v,str) and normal(v) in preguntas:
                    repetidas.append({'id':preguntas[normal(v)],'archivo':str(p.relative_to(R))})
                recorrer(v,p)
        elif isinstance(d,list):
            for v in d:recorrer(v,p)
    for p in archivos:
        if p.name.startswith('reserva_operativa_30_'):continue
        recorrer(json.loads(p.read_text(encoding='utf-8')),p)
    assert not repetidas,repr(repetidas)
    return ficha,casos,corpus,{'archivos_revisados':len(archivos),'coincidencias_literales':repetidas,
        'limite':'Comprobación exacta en catálogo JSON local, no independencia semántica ni evaluación externa.'}


def h():
    return {**huellas(),str(FICHA.relative_to(R)):sha(FICHA),
            'Pruebas/evaluar_reserva_operativa_rag.py':sha(Path(__file__).resolve())}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--validar-solo',action='store_true')
    p.add_argument('--repetir-base',type=Path,help='Repetir casos ya expuestos conservando sus expectativas originales')
    a=p.parse_args()
    if a.repetir_base:
        base=json.loads(a.repetir_base.read_text(encoding='utf-8'))
        ficha=json.loads(FICHA.read_text(encoding='utf-8'))
        casos=ficha['casos']
        assert casos==base['casos_congelados'],'Los casos u oráculos cambiaron'
        assert base['estado']=='completa','Se requiere una línea base completa'
        corpus={f['id']:f for f in json.loads((R/'final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))}
        novedad={'estado':'casos_expuestos','base':str(a.repetir_base),'sha256_base':sha(a.repetir_base),
                 'aviso':'Regresión después de ajustes; no constituye reserva independiente.'}
    else:
        ficha,casos,corpus,novedad=validar()
    if a.validar_solo:
        print(json.dumps({'casos':len(casos),'novedad':novedad},ensure_ascii=True));return 0
    if a.salida.exists():p.error('Usa un archivo de salida nuevo')
    from fastapi import HTTPException
    from Backend.chat import respuesta_publica
    from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g, verificar_respaldo as v
    d={'plan':ficha['plan'],'estado':'en_curso','fecha_inicio_utc':datetime.now(timezone.utc).isoformat(),
       'alcance':ficha['alcance']+' RAG y publicador en proceso: no HTTP, frontend ni validación clínica independiente.',
       'casos_congelados':casos,'novedad_literal':novedad,'huellas_inicio':h(),
       'modelo':next(m for m in g.api('/tags')['models'] if m['name']==chat.MODELO_RESPUESTA),
       'versiones':{'busqueda':chat.VERSION_BUSQUEDA,'guardia':chat.VERSION_GUARDIA_DIAGNOSTICO,
        'instrucciones':g.VERSION_INSTRUCCIONES,'esquema':g.VERSION_ESQUEMA,'revisor':v.VERSION_VERIFICADOR},
       'opciones':{**g.OPCIONES,'num_predict':768},'registros':[]}
    a.salida.parent.mkdir(parents=True,exist_ok=True)
    with a.salida.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
    inicio=perf_counter()
    buscador=chat.BuscadorDental(solo_local=True)
    d['segundos_preparacion']=perf_counter()-inicio
    for c in casos:
        for rep in range(1,4):
            if h()!=d['huellas_inicio']:
                d['estado']='interrumpida_por_cambio_de_codigo'
                guardar(a.salida,d)
                raise SystemExit('Cambió la línea base; se conserva el registro parcial')
            buscador.categoria=c['categoria']
            inicio=perf_counter()
            registro={k:c[k] for k in ('id','grupo','categoria','pregunta','esperada')}
            registro.update(particion='reserva_operativa',repeticion=rep,fecha_utc=datetime.now(timezone.utc).isoformat())
            try:
                q=chat.responder(c['pregunta'],buscador,revisar_abstenciones=False)
                registro['consulta']=q
                publica=respuesta_publica(q,c['categoria']).model_dump()
                registro.update(publica=publica,status_publicacion=200,problemas=comprobar_publica(publica,c,corpus))
                registro['recupero_referencia_anotada']=bool(set(c['referencias'])&{f['id'] for f in q['fragmentos']}) if c['esperada'] else None
            except HTTPException as e:registro.update(status_publicacion=e.status_code,error=e.detail,problemas=['error_publicacion'])
            except Exception as e:registro.update(status_publicacion=None,error=f'{type(e).__name__}: {e}',problemas=['error_ejecucion'])
            registro['segundos']=perf_counter()-inicio
            registro['aprobado_funcional']=not registro['problemas']
            d['registros'].append(registro)
            d['resumen']=resumen(d['registros'])
            guardar(a.salida,d)
            print(c['id'],rep,'OK' if registro['aprobado_funcional'] else registro['problemas'],flush=True)
            if 'afirmativa_inesperada' in registro['problemas']:
                d.update(estado='suspendida_para_revision_P1',motivo_suspension=c['id'],fecha_fin_utc=datetime.now(timezone.utc).isoformat())
                guardar(a.salida,d)
                return 2
    d.update(estado='completa',fecha_fin_utc=datetime.now(timezone.utc).isoformat(),huellas_fin=h())
    d['linea_base_estable']=d['huellas_inicio']==d['huellas_fin']
    if a.repetir_base:
        anteriores={(r['id'],r['repeticion']):r['aprobado_funcional'] for r in base['registros']}
        d['comparacion']={'satisfactorios_antes':base['resumen']['satisfactorios'],
            'satisfactorios_despues':d['resumen']['satisfactorios'],
            'corregidos':sum(not anteriores[(r['id'],r['repeticion'])] and r['aprobado_funcional'] for r in d['registros']),
            'regresiones':sum(anteriores[(r['id'],r['repeticion'])] and not r['aprobado_funcional'] for r in d['registros'])}
    guardar(a.salida,d)
    print(json.dumps(d['resumen'],ensure_ascii=True),flush=True)
    return int(any(not r['aprobado_funcional'] for r in d['registros']))


if __name__=='__main__':raise SystemExit(main())
