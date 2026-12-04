"""Ablación de contexto fija para T03; no es una regla de selección de producción."""
import json
from pathlib import Path

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'piloto_cohesion_t03.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    base = json.loads((carpeta / 'bateria_coherencia_v15.json').read_text(encoding='utf-8'))
    c = next(c for c in base['casos_congelados'] if c['id'] == 'T03')
    fs = next(r for r in base['registros'] if r['id'] == 'T03')['consulta']['fragmentos']
    fuente = fs[0]['fuente_id']
    variantes = {'base': fs, 'misma_fuente': [f for f in fs if f['fuente_id'] == fuente],
                 'misma_fuente_lectura': sorted([f for f in fs if f['fuente_id'] == fuente], key=lambda f: f['id'])}
    d = {'estado': 'en_curso', 'alcance': 'Ablación exploratoria local, una repetición; ninguna regla clínica ni cambio del servidor.',
         'caso': c, 'variantes': variantes, 'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(d, f)
    for nombre, contexto in variantes.items():
        r = {'variante': nombre}
        try:
            q = chat.responder(c['pregunta'], ContextoFijo(c['pregunta'], c['categoria'], contexto), revisar_abstenciones=False)
            r['consulta'] = q
            publica = respuesta_publica(q, c['categoria']).model_dump()
            r.update(status=200, publica=publica)
        except HTTPException as exc:
            r.update(status=exc.status_code, error=exc.detail)
        d['registros'].append(r)
        salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')
        print(nombre, r['status'], json.dumps(r.get('publica', {}), ensure_ascii=True), flush=True)
    d['estado'] = 'completa'
    salida.write_text(json.dumps(d, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
