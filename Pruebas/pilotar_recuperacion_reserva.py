"""Candidatos de recuperación aislados; no modifica el servidor ni la reserva inicial."""
import json
import re
from pathlib import Path
from unittest.mock import patch

from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat


def main():
    carpeta = Path('final_docker/ChatbotRAG/resultados')
    salida = carpeta / 'piloto_recuperacion_reserva_30.json'
    if salida.exists():
        raise SystemExit('La salida ya existe')
    base = json.loads((carpeta / 'reserva_operativa_30_v1.json').read_text(encoding='utf-8'))
    buscador = chat.BuscadorDental(solo_local=True)
    intenciones = chat.intenciones_busqueda
    etapa = chat.consulta_etapa_temprana

    def comparaciones(pregunta):
        resultado = intenciones(pregunta)
        if re.search(r'diferencia|compara', chat.normalizar(pregunta)) and 'definición' not in resultado:
            resultado += ' definición aspectos generales'
        return resultado.strip()

    def etapa_inicial(pregunta, categoria):
        consulta = etapa(pregunta, categoria)
        if consulta and 'definición' in comparaciones(pregunta):
            return 'query: caries dental lesión inicial pérdida minerales esmalte mancha blanca antes agujero'
        return consulta

    datos = {'estado': 'en_curso', 'base': 'reserva_operativa_30_v1.json',
             'alcance': 'Piloto local en proceso; mismos modelos y publicación. Sin cambio de producción.',
             'registros': []}
    with salida.open('x', encoding='utf-8') as f:
        json.dump(datos, f)
    for caso in base['casos_congelados']:
        if caso['id'] not in ('R07', 'R22', 'R08', 'R20', 'R26', 'R27'):
            continue
        buscador.categoria = caso['categoria']
        for rep in range(1, 4):
            with patch.object(chat, 'intenciones_busqueda', comparaciones), patch.object(chat, 'consulta_etapa_temprana', etapa_inicial):
                consulta = chat.responder(caso['pregunta'], buscador, revisar_abstenciones=False)
            publica = respuesta_publica(consulta, caso['categoria']).model_dump()
            r = {'id': caso['id'], 'repeticion': rep, 'consulta': consulta, 'publica': publica,
                 'coincide': publica['informacion_suficiente'] == caso['esperada']}
            datos['registros'].append(r)
            salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')
            print(caso['id'], rep, r['coincide'], publica['respuesta'], flush=True)
    datos['estado'] = 'completa'
    salida.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding='utf-8')


if __name__ == '__main__':
    main()
