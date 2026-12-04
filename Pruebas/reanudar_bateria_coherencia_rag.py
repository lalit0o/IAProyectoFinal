"""Continuar casos completos pendientes y unir evidencia sin sobrescribirla."""
from collections import Counter
from copy import deepcopy
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys

from Pruebas import ejecutar_bateria_ampliada_rag as ejecutar

R = Path(__file__).resolve().parents[1]
INICIAL = R / 'final_docker/ChatbotRAG/resultados/bateria_ampliada_coherencia_v14.json'
PARTE = R / 'final_docker/ChatbotRAG/resultados/bateria_coherencia_v14_reanudacion.json'
UNIDA = R / 'final_docker/ChatbotRAG/resultados/bateria_coherencia_v14_unificada.json'


def leer(p):
    return json.loads(p.read_text(encoding='utf-8'))


def main():
    a = leer(INICIAL)
    if a['estado'] != 'en_curso' or UNIDA.exists():
        raise SystemExit('La parte inicial debe estar interrumpida y la salida unificada no existir.')
    if ejecutar.huellas() != a['huellas_inicio']:
        raise SystemExit('La línea base cambió; no se mezclan versiones.')
    conteos = Counter(r['id'] for r in a['registros'])
    if any(n != 3 for n in conteos.values()):
        raise SystemExit('Hay una pregunta con repeticiones parciales: requiere recuperación por ensayo.')
    for id in conteos:
        if {r['repeticion'] for r in a['registros'] if r['id'] == id} != {1, 2, 3}:
            raise SystemExit('Repeticiones incompletas o duplicadas.')
    pendientes = [c['id'] for c in a['casos_congelados'] if c['id'] not in conteos]
    if not PARTE.exists():
        sys.argv = ['ejecutar_bateria_ampliada_rag', '--ids', *pendientes,
                    '--comparar-con', str(R/'final_docker/ChatbotRAG/resultados/bateria_ampliada_v13_corregida.json'),
                    '--salida', str(PARTE)]
        ejecutar.main()
    b = leer(PARTE)
    if b['estado'] != 'completa':
        raise SystemExit('La segunda parte no está completa; se conservan ambas sin unificar.')
    for k in ('huellas_inicio', 'versiones', 'opciones'):
        if a[k] != b[k]:
            raise SystemExit('No coinciden las condiciones: ' + k)
    if a['modelo']['digest'] != b['modelo']['digest']:
        raise SystemExit('Cambió el digest del modelo.')
    registros = a['registros'] + b['registros']
    claves = {(r['id'], r['repeticion']) for r in registros}
    esperadas = {(c['id'], n) for c in a['casos_congelados'] for n in range(1, 4)}
    if claves != esperadas or len(registros) != len(claves):
        raise SystemExit('Faltan ensayos o hay duplicados; no se declara completa.')
    u = deepcopy(a)
    u.update(estado='completa', registros=registros, fecha_fin_utc=b['fecha_fin_utc'],
             resumen=ejecutar.resumen(registros), huellas_fin=ejecutar.huellas())
    u['linea_base_estable'] = u['huellas_fin'] == u['huellas_inicio']
    if not u['linea_base_estable']:
        raise SystemExit('Cambió la línea base al cerrar.')
    u['segundos_total'] = (datetime.fromisoformat(u['fecha_fin_utc'])-datetime.fromisoformat(u['fecha_inicio_utc'])).total_seconds()
    u['segundos_preparacion_indice'] = a['segundos_preparacion_indice']+b['segundos_preparacion_indice']
    u['recuperacion'] = {'motivo':'Interrupción del servidor seguida de pausa explícita del usuario; se reanuda por indicación posterior.',
        'partes':[{'archivo':str(p.relative_to(R)),'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'ensayos':len(leer(p)['registros'])} for p in (INICIAL,PARTE)],
        'tiempo':'Duración total de calendario, incluida la pausa; preparación acumulada de ambos índices. Las latencias por ensayo se conservan sin imputar la pausa.'}
    with UNIDA.open('x',encoding='utf-8') as f:
        json.dump(u,f,ensure_ascii=False,indent=2)
    print('Unificada:',json.dumps(u['resumen']),flush=True)


if __name__ == '__main__':
    main()
