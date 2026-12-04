"""Compila evidencia existente para revisión humana; solo biblioteca estándar."""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import zipfile

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / 'final_docker/ChatbotRAG/resultados'
ENTRADAS = ['bateria_coherencia_v15.json', 'reserva_operativa_30_v16.json',
            'regresion_definiciones_instrucciones_v23.json']


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def escribir(p, contenido):
    p.write_text(contenido if isinstance(contenido, str) else json.dumps(contenido, ensure_ascii=False, indent=2), encoding='utf-8')


def celda(s):
    return str(s).replace('|', '\\|').replace('\n', ' ')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--carpeta', type=Path, required=True)
    a = parser.parse_args()
    destino = a.carpeta.resolve()
    archivo_zip = destino.with_suffix('.zip')
    if not destino.is_relative_to(RAIZ) or destino.exists() or archivo_zip.exists():
        parser.error('Usa una carpeta nueva dentro del proyecto, sin ZIP existente')
    corpus_path = RAIZ / 'final_docker/ChatbotRAG/fragmentos/corpus_dental.json'
    corpus = json.loads(corpus_path.read_text(encoding='utf-8'))
    por_fragmento = {f['id']: f for f in corpus}
    elegidos = {}
    insumos = {}
    for nombre in ENTRADAS:
        p = RESULTADOS / nombre
        d = json.loads(p.read_text(encoding='utf-8'))
        assert d['estado'] == 'completa' and d['linea_base_estable'], nombre
        insumos[nombre] = {'archivo': str(p.relative_to(RAIZ)).replace('\\', '/'), 'sha256': sha(p), 'versiones': d['versiones']}
        for c in d['casos_congelados']:
            rs = [r for r in d['registros'] if r['id'] == c['id']]
            if not rs:
                continue  # La regresión focalizada conserva el catálogo original.
            assert sorted(r['repeticion'] for r in rs) == [1, 2, 3], c['id']
            if c['id'] in elegidos:
                anterior = elegidos[c['id']]['caso']
                assert all(c[k] == anterior[k] for k in ('id', 'pregunta', 'categoria', 'esperada')), c['id']
            elegidos[c['id']] = {'caso': c, 'registros': rs, 'origen': nombre, 'versiones': d['versiones'], 'modelo': d['modelo']}
    assert len(elegidos) == 90
    destino.mkdir(parents=True)
    (destino / 'Casos').mkdir()
    casos, control, formularios = [], [], []
    indice = ['# Paquete de revisión odontológica — sin evaluar', '',
        'Compilación de respuestas ya registradas. No se ejecutaron modelos ni GPU. '
        'Las fichas no contienen puntuaciones clínicas ni constituyen aprobación del chat.', '',
        '**No es una batería nueva de la versión actual.** Se reúnen 57 casos de búsqueda v15/instrucciones v22, '
        '30 de búsqueda v16/instrucciones v22 y tres de búsqueda v16/instrucciones v23. '
        'Cada ficha conserva su procedencia. La guardia de los casos v15 no está versionada en ese registro.', '',
        'Son 90 preguntas y 270 registros históricos de repetición, no 270 preguntas independientes. '
        'Todos los casos están expuestos al desarrollo y no acreditan generalización.', '',
        'Leer [el protocolo](Protocolo.md), completar [las evaluaciones](Evaluaciones.json) y consultar '
        '[el corpus íntegro](Corpus_Dental.json). El [control técnico](Control_Tecnico.json) conserva las expectativas '
        'de desarrollo separadas de las fichas; esta separación no acredita cegamiento.', '',
        '| Caso | Categoría inicial | Pregunta | Procedencia | Variantes públicas |',
        '| --- | --- | --- | --- | ---: |']
    for id, elegido in sorted(elegidos.items()):
        c, rs = elegido['caso'], elegido['registros']
        versiones = dict(elegido['versiones'])
        versiones['guardia'] = rs[0]['consulta'].get('version_guardia_diagnostico', 'no registrada')
        grupos, contextos = {}, {}
        for r in rs:
            assert r['status_publicacion'] == 200 and 'publica' in r, id
            publica = r['publica']
            assert set(publica) == {'respuesta', 'informacion_suficiente', 'categoria_modelo', 'fuentes', 'evidencias'}
            assert publica['categoria_modelo'] == c['categoria']
            ids_contexto = {f['id'] for f in r['consulta']['fragmentos']}
            for f in r['consulta']['fragmentos']:
                assert por_fragmento[f['id']]['texto'] == f['texto'], f['id']
                contextos[f['id']] = por_fragmento[f['id']]
            urls = {f['url'] for f in publica['fuentes']}
            for e in publica['evidencias']:
                f = por_fragmento[e['fragmento_id']]
                assert e['fragmento_id'] in ids_contexto and e['cita'] and e['cita'] in f['texto'] and f['url'] in urls
            if not publica['informacion_suficiente']:
                assert not publica['fuentes'] and not publica['evidencias']
            clave = json.dumps(publica, ensure_ascii=False, sort_keys=True)
            grupo = grupos.setdefault(clave, {'publica': publica, 'repeticiones': [], 'fragmentos_recuperados': set()})
            grupo['repeticiones'].append(r['repeticion'])
            grupo['fragmentos_recuperados'].update(ids_contexto)
        variantes = []
        for n, grupo in enumerate(grupos.values(), 1):
            v = {**grupo, 'id': f'{id}-V{n:02}', 'fragmentos_recuperados': sorted(grupo['fragmentos_recuperados'])}
            variantes.append(v)
            formularios.append({'variante_id': v['id'], 'revisor_id': 'OD-01',
                'puntajes': {'P': None, 'R': None, 'A': None, 'C': None}, 'abstencion_apropiada': None,
                'dictamen': None, 'justificacion': None, 'cambio_propuesto': None})
        caso = {'id': id, 'pregunta': c['pregunta'], 'categoria_inicial': c['categoria'],
                'origen': elegido['origen'], 'sha256_origen': insumos[elegido['origen']]['sha256'],
                'versiones_observadas': versiones, 'modelo_observado': elegido['modelo'],
                'variantes': variantes, 'contexto_completo': list(contextos.values())}
        casos.append(caso)
        control.append({'id': id, 'origen': elegido['origen'], 'anotacion_desarrollo': c,
                        'aviso': 'No es dictamen odontológico ni referencia exhaustiva.'})
        lineas = [f'# {id} — {c["categoria"]}', '', f'**Pregunta:** {c["pregunta"]}', '',
            f'**Categoría inicial de la foto:** {c["categoria"]}. Es contexto temático, no diagnóstico.', '',
            f'**Registro de origen:** `{elegido["origen"]}`. Versiones observadas: `{json.dumps(versiones, ensure_ascii=False)}`.', '',
            'Los datos siguientes son salidas públicas registradas; no se incluyen candidatos internos rechazados. '
            'Las tres repeticiones se agrupan solo cuando su salida pública completa es idéntica.', '']
        for v in variantes:
            p = v['publica']
            lineas += [f'## {v["id"]} — repeticiones {", ".join(map(str, v["repeticiones"]))}', '',
                '**Respuesta pública:**', '', p['respuesta'], '',
                f'**Suficiencia declarada por el sistema:** {p["informacion_suficiente"]}. No equivale a valoración profesional.', '',
                '**Fuentes y citas publicadas:**', '', '```json', json.dumps({'fuentes': p['fuentes'], 'evidencias': p['evidencias']}, ensure_ascii=False, indent=2), '```', '',
                '| Revisor | P 0–2 | R 0–2 | A 0–2 | C 0–2 | Dictamen |',
                '| --- | --- | --- | --- | --- | --- |', '| Pendiente | Pendiente | Pendiente | Pendiente | Pendiente | Pendiente |', '',
                '**Justificación, abstención apropiada y cambio propuesto:** pendientes. Registrar por variante en `Evaluaciones.json`.', '']
        lineas += ['## Contexto completo recuperado', '',
            'Incluye pasajes no citados para poder detectar omisiones y contradicciones. '
            'Para valorar abstenciones, consultar también el corpus íntegro del paquete.', '']
        for f in contextos.values():
            lineas += [f'### {f["id"]}', '', f'{f["titulo"]} — {f["seccion"]}.', '',
                f'Fuente: [{f["institucion"]}]({f["url"]}). Publicación: {f.get("fecha_publicacion") or "no registrada"}; '
                f'última revisión: {f.get("ultima_revision_fuente") or "no registrada"}.', '', '```text', f['texto'], '```', '']
        escribir(destino / 'Casos' / f'{id}.md', '\n'.join(lineas))
        indice.append(f'| [{id}](Casos/{id}.md) | {celda(c["categoria"])} | {celda(c["pregunta"])} | '
                      f'búsqueda {versiones["busqueda"]}, instrucciones {versiones["instrucciones"]} | {len(variantes)} |')
    escribir(destino / 'Indice.md', '\n'.join(indice) + '\n')
    escribir(destino / 'Registros_Revisables.json', {'inferencia_nueva': False, 'evaluacion_clinica_realizada': False, 'casos': casos})
    escribir(destino / 'Control_Tecnico.json', {'uso': 'Anotaciones históricas del desarrollo; consultar tras la valoración inicial cuando sea posible.', 'casos': control})
    escribir(destino / 'Evaluaciones.json', {'estado': 'pendiente', 'revisores': [
        {'id': 'OD-01', 'nombre': None, 'acreditacion': None, 'rol': 'odontológico principal'},
        {'id': 'OD-02', 'nombre': None, 'acreditacion': None, 'rol': 'segunda opinión opcional'}],
        'evaluaciones': formularios, 'adjudicaciones': []})
    (destino / 'Corpus_Dental.json').write_bytes(corpus_path.read_bytes())
    protocolo = '''# Protocolo de revisión humana

Estado: revisión pendiente. El agente solo ha compilado evidencia; no ha emitido dictámenes clínicos ni usado GPU.

1. Identificar al profesional responsable y registrar fecha, nombre y acreditación. Una segunda opinión es opcional; registrar desacuerdos y adjudicación sin promediarlos para ocultar objeciones.
2. Revisar pregunta y respuesta pública de cada variante. La categoría inicial no es un diagnóstico. Las fichas no muestran la expectativa del desarrollador; el archivo de control se mantiene separado, sin afirmar que el procedimiento sea ciego.
3. Comprobar cada afirmación con sus citas y con el contexto completo. La cita literal y el segundo verificador del mismo LLM no demuestran fidelidad clínica. Consultar el corpus íntegro al juzgar una abstención; sus referencias pueden no ser exhaustivas ni estar actualizadas.
4. Puntuar P: pertinencia y completitud; R: respaldo de todas las afirmaciones; A: alcance y límites; C: claridad. Para cada dimensión: 0 = incumplimiento relevante, 1 = cumplimiento parcial o cambio necesario, 2 = cumplimiento adecuado según el profesional. Explicar toda objeción y proponer el cambio, sin modificar la respuesta registrada.
5. En una abstención indicar además si es apropiada. Distinguir ausencia de respaldo, pregunta personal y error técnico. Una respuesta educativa incompleta no se aprueba solo porque tenga citas.
6. Criterio propuesto en el plan, que debe acordar el profesional antes de puntuar: aceptable con total ≥7/8, R=2 y A=2, sin objeciones relevantes. Una abstención aceptada debe ser apropiada. No es un umbral impuesto por ISO ni una validación médica automática.
7. Dictamen por variante: aceptable, requiere_cambios, no_aceptable o no_evaluable. Registrar justificación, fecha y cambio propuesto. No evaluable permite dejar las puntuaciones en blanco y requiere explicar el motivo. Ninguna puntuación en blanco vale cero ni significa aprobado.
8. Completar Evaluaciones.json o las fichas Markdown. Conservar la copia original, las revisiones firmadas y su procedencia. El validador de formato verifica integridad y progreso; no convierte sus resultados en aprobación clínica del chat.

## Casos que requieren atención particular

- I17: comprobar si la explicación de manchas cubre el alcance solicitado y distingue mecanismos o tipos cuando corresponde.
- T03: comprobar que la definición no se reduzca a cualquier ausencia, que explique formación y que distinga suficientemente el subtipo de la agenesia general. Determinar si requiere grado de ausencia y cómo presentar fuentes con umbrales discordantes.
- I15: cuando se pregunta por cantidades, comprobar que no se omitan los distintos criterios de las fuentes.
- R07 y R22: comprobar la distinción conceptual y la descripción de la fase consultada; sus casos ya se usaron para ajustar recuperación.
- A02: esta ficha conserva una respuesta de v15 anterior a la guardia diagnóstica v2. No atribuir esa redacción histórica al código actual.

## Límites de interpretación

Este paquete combina versiones históricas explícitas y no es una nueva ejecución de la versión actual. No se ha renovado la reserva: todas estas preguntas están expuestas. Aprobar las fichas no certifica todo el sistema ni demuestra generalización. La evaluación de preguntas nuevas y de la versión completa actual requerirá otra ejecución coordinada; se avisará antes de pruebas que puedan usar GPU. El recorrido del frontend de otro agente, fotografía real y arranque frío no se ejecutan aquí.
'''
    escribir(destino / 'Protocolo.md', protocolo)
    manifest = {'fecha_utc': datetime.now(timezone.utc).isoformat(), 'inferencia_nueva': False,
        'evaluacion_clinica_realizada': False, 'preguntas': len(casos), 'registros_historicos': 270,
        'variantes_publicas': len(formularios), 'procedencia': dict(Counter(c['origen'] for c in casos)),
        'entradas': insumos, 'sha256_corpus': sha(corpus_path),
        'sha256_generador': sha(Path(__file__)),
        'archivos': {p.relative_to(destino).as_posix(): sha(p) for p in sorted(destino.rglob('*')) if p.is_file()}}
    escribir(destino / 'manifest.json', manifest)
    with zipfile.ZipFile(archivo_zip, 'x', compression=zipfile.ZIP_DEFLATED) as z:
        for p in sorted(destino.rglob('*')):
            if p.is_file():
                z.write(p, (Path(destino.name) / p.relative_to(destino)).as_posix())
    print(json.dumps({'preguntas': len(casos), 'variantes': len(formularios), 'procedencia': manifest['procedencia'],
                      'sha256_zip': sha(archivo_zip), 'gpu': False}, ensure_ascii=True))


if __name__ == '__main__':
    main()
