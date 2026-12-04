"""Comparar orden de lectura y antecedentes de contraste sin cambiar el corpus."""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
from unittest.mock import patch

from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat
from final_docker.ChatbotRAG import comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo
from fastapi import HTTPException

RAIZ = Path(__file__).resolve().parents[1]


def ampliar_y_ordenar(fragmentos, corpus, tokens, pregunta=''):
    """Piloto genérico: antecedentes de 'el otro grupo' y orden de la fuente."""
    por_id = {f['id']:i for i,f in enumerate(corpus)}
    elegidos = {f['id']:deepcopy(f) for f in fragmentos}
    total = sum(tokens(f['texto']) for f in fragmentos)
    if 'definición' in chat.intenciones_busqueda(pregunta):
        for f in fragmentos:
            if not chat.afinidad_intencion(pregunta,f['seccion']):
                continue
            apertura=next((p for p in corpus if p.get('fuente_id')==f.get('fuente_id') and p['seccion']==f['seccion']),None)
            if apertura is not None:
                n=tokens(apertura['texto'])
                if apertura['id'] not in elegidos and len(elegidos)<6 and total+n<=1800:
                    elegidos[apertura['id']]={**deepcopy(apertura),'incluido_por_contexto':True}
                    total+=n
    for f in fragmentos:
        if not re.match(r'\s*(?:el otro|la otra|los otros|las otras)\s+(?:grupo|tipo|forma|clase)',f['texto'],re.IGNORECASE):
            continue
        indice = por_id[f['id']]
        anteriores = []
        for i in range(max(0,indice-2),indice):
            p = corpus[i]
            if p.get('fuente_id')==f.get('fuente_id') and p['seccion']==f['seccion']:
                anteriores.append(p)
        for p in anteriores:
            n = tokens(p['texto'])
            if p['id'] not in elegidos and len(elegidos)<6 and total+n<=1800:
                elegidos[p['id']]={**deepcopy(p),'incluido_por_contexto':True}
                total+=n
    fuentes = list(dict.fromkeys(f.get('fuente_id',f['id']) for f in fragmentos))
    return sorted(elegidos.values(),key=lambda f:(fuentes.index(f.get('fuente_id',f['id'])),por_id[f['id']]))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--salida',type=Path,required=True)
    p.add_argument('--ids',nargs='+',default=['I17','T03'])
    p.add_argument('--refuerzo-definicion',action='store_true')
    a=p.parse_args()
    if a.salida.exists():p.error('Usa una salida nueva')
    base=json.loads((RAIZ/'final_docker/ChatbotRAG/resultados/bateria_ampliada_v13_corregida.json').read_text(encoding='utf-8'))
    casos={c['id']:c for c in base['casos_congelados']}
    if set(a.ids)-casos.keys():p.error('ID desconocido')
    contextos={r['id']:r['consulta']['fragmentos'] for r in base['registros'] if r['repeticion']==1}
    corpus=json.loads((RAIZ/'final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_text(encoding='utf-8'))
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(chat.MODELO_BUSQUEDA,local_files_only=True)
    tokens=lambda t:len(tokenizer.encode(t,truncation=False))
    d={'plan':'PT-RAG-001','fecha_utc':datetime.now(timezone.utc).isoformat(),'estado':'en_curso',
       'alcance':'Piloto de coherencia documental; no cambia producción, corpus ni modelo.',
       'refuerzo_definicion':a.refuerzo_definicion,
       'sha256_corpus':hashlib.sha256((RAIZ/'final_docker/ChatbotRAG/fragmentos/corpus_dental.json').read_bytes()).hexdigest(),'pares':[]}
    a.salida.parent.mkdir(parents=True,exist_ok=True)
    with a.salida.open('x',encoding='utf-8') as f:json.dump(d,f)
    for id in a.ids:
        c=casos[id]
        variantes={'antes':contextos[id],'candidata':ampliar_y_ordenar(contextos[id],corpus,tokens,c['pregunta'])}
        for rep in range(1,4):
            par={'id':id,'repeticion':rep,'pregunta':c['pregunta'],'esperada':c['esperada']}
            for nombre,fs in variantes.items():
                r={}
                try:
                    original=g.mensajes
                    def mensajes(caso):
                        ms=original(caso)
                        if a.refuerzo_definicion and nombre=='candidata' and 'definición' in chat.intenciones_busqueda(caso['pregunta']):
                            ms.append({'role':'system','content':'En esta definición, expresa primero el rasgo que distingue el concepto según las fuentes; no lo sustituyas por un recuento de elementos. Si la pregunta no pide una cantidad, no introduzcas límites numéricos. Mantén citas literales, el alcance de las fuentes y la abstención ante casos individuales sin datos.'})
                        return ms
                    with patch.object(g,'mensajes',mensajes):
                        q=chat.responder(c['pregunta'],ContextoFijo(c['pregunta'],c['categoria'],fs),revisar_abstenciones=False)
                    r['consulta']=q
                    publica=respuesta_publica(q,c['categoria']).model_dump()
                    r.update(publica=publica,status=200,coincide=publica['informacion_suficiente']==c['esperada'])
                except HTTPException as e:r.update(status=e.status_code,error=e.detail,coincide=False)
                except Exception as e:r.update(status=None,error=f'{type(e).__name__}: {e}',coincide=False)
                par[nombre]=r
                print(id,rep,nombre,r['status'],r.get('publica',{}).get('respuesta',r.get('error')),flush=True)
            d['pares'].append(par)
            a.salida.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
    d['estado']='completa'
    d['resumen']={k:sum(p[k]['coincide'] for p in d['pares']) for k in ('antes','candidata')}
    a.salida.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')


if __name__=='__main__':main()
