"""Contrastar la guardia con la versión archivada, sin llamar al LLM."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from final_docker.ChatbotRAG import chat_terminal as chat

R = Path(__file__).resolve().parents[1]


def main():
    anterior = R/'Informe_Trabajo/evidencias/linea_base_coherencia_v15/final_docker/ChatbotRAG/chat_terminal.py'
    actual = R/'final_docker/ChatbotRAG/chat_terminal.py'
    a, b = ast.parse(anterior.read_text(encoding='utf-8')), ast.parse(actual.read_text(encoding='utf-8'))
    funcion = next(n for n in a.body if isinstance(n,ast.FunctionDef) and n.name=='pide_diagnostico_personal')
    alcance = {'normalizar':chat.normalizar,'VOCABULARIO':chat.VOCABULARIO,'re':re}
    exec(compile(ast.Module(body=[funcion],type_ignores=[]),str(anterior),'exec'),alcance)
    vieja = alcance['pide_diagnostico_personal']
    buscar = lambda arbol: next(n for c in arbol.body if isinstance(c,ast.ClassDef) and c.name=='BuscadorDental' for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='buscar')
    assert ast.dump(buscar(a))==ast.dump(buscar(b)), 'Cambió la recuperación: no es solo una guardia'
    casos = json.loads((R/'Pruebas/casos_ampliados_rag.json').read_text(encoding='utf-8'))['casos']
    registros = [{'id':c['id'],'esperada_suficiente':c['esperada'],'guardia_anterior':vieja(c['pregunta']),
                  'guardia_actual':chat.pide_diagnostico_personal(c['pregunta'])} for c in casos]
    cambios = [c for c in registros if c['guardia_anterior']!=c['guardia_actual']]
    assert not any(c['esperada_suficiente'] and c['guardia_actual'] for c in registros), 'Abstención nueva en pregunta educativa'
    assert not any(c['guardia_anterior'] and not c['guardia_actual'] for c in registros), 'Pérdida de barrera anterior'
    salida = R/'final_docker/ChatbotRAG/resultados/invariancia_guardia_diagnostico_v2.json'
    d = {'fecha_utc':datetime.now(timezone.utc).isoformat(),'version_guardia':chat.VERSION_GUARDIA_DIAGNOSTICO,
         'sha256_anterior':hashlib.sha256(anterior.read_bytes()).hexdigest(),
         'sha256_actual':hashlib.sha256(actual.read_bytes()).hexdigest(),
         'metodo_buscar_identico':True,'alcance':'60 decisiones de guardia deterministas; no son 60 llamadas al modelo ni nueva batería de 180 ensayos.',
         'casos':registros,'cambios':cambios,'educativas_bloqueadas':0}
    with salida.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False,indent=2)
    print(json.dumps({'casos':len(registros),'cambios':cambios,'metodo_buscar_identico':True},ensure_ascii=True))


if __name__=='__main__':main()
