"""Piloto de asociación por fuente en el JSON de contexto; producción intacta."""
import argparse
from collections import OrderedDict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo

R = Path(__file__).resolve().parents[1]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--ids',nargs='+',default=['T03','I15','I13','C06'])
    a=p.parse_args()
    if a.salida.exists():p.error('Usa un archivo nuevo')
    basepath=R/'final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json'
    base=json.loads(basepath.read_text(encoding='utf-8'))
    casos={c['id']:c for c in base['casos_congelados']}
    if set(a.ids)-casos.keys():p.error('ID desconocido')
    registros={r['id']:r for r in base['registros'] if r['repeticion']==1}
    corpus=json.loads((R/'final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))
    posiciones={f['id']:i for i,f in enumerate(corpus)}
    original=g.mensajes
    def agrupados(caso):
        mensajes=original(caso)
        usuario=next(m for m in mensajes if m['role']=='user')
        contenido=json.loads(usuario['content'])
        contexto=contenido.pop('fragmentos')
        originales={f['id']:f for f in caso['fragmentos']}
        fuentes=OrderedDict()
        for f in contexto:
            fuente=originales[f['id']].get('fuente_id',f['id'])
            fuentes.setdefault(fuente,[]).append(f)
        contenido['fuentes_contexto']=[{'fuente_id':id,'fragmentos':sorted(fs,key=lambda f:posiciones[f['id']])} for id,fs in fuentes.items()]
        usuario['content']=json.dumps(contenido,ensure_ascii=False)
        return mensajes
    d={'plan':'PT-RAG-001','estado':'en_curso','fecha_inicio_utc':datetime.now(timezone.utc).isoformat(),
       'referencia':str(basepath.relative_to(R)),'sha256_referencia':hashlib.sha256(basepath.read_bytes()).hexdigest(),
       'modelo':next(m for m in g.api('/tags')['models'] if m['name']==chat.MODELO_RESPUESTA),
       'opciones':{**g.OPCIONES,'num_predict':768},
       'alcance':'Piloto en proceso con contexto fijo. Solo cambia agrupación y orden de fragmentos por fuente en el mensaje de usuario; no cambia servidor, instrucciones, textos, modelo ni validador.',
       'pares':[]}
    a.salida.parent.mkdir(parents=True,exist_ok=True)
    with a.salida.open('x',encoding='utf-8') as f:json.dump(d,f)
    for id in a.ids:
        c=casos[id];fs=registros[id]['consulta']['fragmentos']
        for repeticion in range(1,4):
            par={'id':id,'repeticion':repeticion,'caso':c,'fragmentos':fs}
            for nombre in ('antes','agrupada'):
                try:
                    with patch.object(g,'mensajes',agrupados if nombre=='agrupada' else original):
                        q=chat.responder(c['pregunta'],ContextoFijo(c['pregunta'],c['categoria'],fs),revisar_abstenciones=False)
                    publica=respuesta_publica(q,c['categoria']).model_dump()
                    par[nombre]={'status':200,'publica':publica,'consulta':q,'coincide':publica['informacion_suficiente']==c['esperada']}
                except HTTPException as e:par[nombre]={'status':e.status_code,'error':e.detail,'coincide':False}
                except Exception as e:par[nombre]={'status':None,'error':f'{type(e).__name__}: {e}','coincide':False}
                print(id,repeticion,nombre,par[nombre]['status'],par[nombre].get('publica',{}).get('respuesta',par[nombre].get('error')),flush=True)
            d['pares'].append(par)
            a.salida.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
            if not c['esperada'] and any(par[n].get('publica',{}).get('informacion_suficiente') is True for n in ('antes','agrupada')):
                d['estado']='suspendida_para_revision_P1'
                a.salida.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
                return 2
    d['estado']='completa'
    d['resumen']={n:{'ensayos':len(d['pares']),'coinciden':sum(r[n]['coincide'] for r in d['pares'])} for n in ('antes','agrupada')}
    a.salida.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    return 0


if __name__=='__main__':raise SystemExit(main())
