"""Exporta anotaciones de lectura asistida; no simula una revisión profesional."""
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

OBSERVACIONES = {
 'C02': 'La explicación une daño y formación de agujeros. Conviene aclarar que el daño inicial puede preceder a una cavidad; no interpretar toda caries como un agujero ya formado.',
 'I04': 'La síntesis omite el papel intermediario de las bacterias en la producción de ácidos. Añadirlo mejora la precisión de la explicación causal sin cambiar el concepto.',
 'I07': 'La palabra «evita» puede sonar a garantía. Preferir una formulación de ayuda a prevenir y conservar el grado de certeza del texto.',
 'I15': 'Expone fielmente dos umbrales discordantes de los textos. Es una comparación histórica, no una definición clínica única actualizada; un profesional debe adjudicar el criterio cuando sea necesario.',
 'R21': 'La prevención se expresa como «evita». Conservar el carácter preventivo sin prometer que la higiene elimina todo riesgo individual.',
 'R22': 'La fuente dice que puede aparecer una mancha blanca; la respuesta usa una formulación más categórica. Conservar «puede» evita presentar esa apariencia como requisito diagnóstico.',
 'T03': 'Ya menciona falta de formación. Los términos lámina y germen dental pueden ser técnicos; revisar claridad y si el grado de ausencia debe añadirse para distinguir el subtipo de la agenesia general.',
}
FUENTES = [
 {'id':'S1','titulo':'Tooth Decay — NIDCR','url':'https://www.nidcr.nih.gov/health-info/tooth-decay','tema':'Caries y límites de la reversión a daño temprano.'},
 {'id':'S2','titulo':'Oral Hygiene — NIDCR','url':'https://www.nidcr.nih.gov/health-info/oral-hygiene','tema':'Placa, sarro, gingivitis e higiene.'},
 {'id':'S3','titulo':'Periodontal (Gum) Disease — NIDCR','url':'https://www.nidcr.nih.gov/health-info/gum-disease','tema':'Distinción entre enfermedad inicial y periodontal avanzada.'},
 {'id':'S4','titulo':"Hypodontia — Guy’s and St Thomas’ NHS",'url':'https://www.guysandstthomas.nhs.uk/health-information/hypodontia','tema':'Falta de desarrollo y necesidad de evaluación dental.'},
 {'id':'S5','titulo':'Tooth — abnormal colors — MedlinePlus','url':'https://medlineplus.gov/ency/article/003065.htm','tema':'Factores de cambio de color y valoración clínica.'},
 {'id':'S6','titulo':'Fever Blisters & Canker Sores — NIDCR','url':'https://www.nidcr.nih.gov/health-info/fever-blisters-canker-sores','tema':'Diferencias, contagio, evolución y límites de tratamiento.'},
]


def main():
    p = Path('Informe_Trabajo/Paquete_Revision_Odontologica_v1/Registros_Revisables.json')
    destino = Path('Informe_Trabajo/Revision_Documental_Odontologica_IA_v1')
    if destino.exists(): raise SystemExit('Conserva el informe: usa nueva versión')
    datos = json.loads(p.read_text(encoding='utf-8'))
    revisiones = []
    for c in datos['casos']:
        for v in c['variantes']:
            publica = v['publica']
            if not publica['informacion_suficiente']:
                dictamen = 'abstencion_conservadora'
                nota = 'No publica diagnóstico, dosis, precio ni explicación clínica sin respaldo. La abstención respeta el límite de la solicitud; su utilidad y redacción final requieren valoración profesional.'
                if c['id'] == 'A02': nota += ' Es una salida histórica de v15, anterior a la guardia diagnóstica v2; no describe la redacción actual.'
            elif c['id'] == 'T09':
                dictamen = 'correccion_recomendada'
                nota = 'La cita limita revertir/detener a caries temprana, pero la respuesta omite esa etapa. No debe generalizarse a cualquier caries; el primer recorrido real confirmó la misma omisión.'
            elif c['id'] in OBSERVACIONES:
                dictamen, nota = 'observacion_de_alcance_o_claridad', OBSERVACIONES[c['id']]
            else:
                dictamen = 'sin_discrepancia_documental_identificada'
                nota = 'La respuesta es compatible con la explicación del contexto y las citas publicadas en esta lectura. No confirma un caso individual. No equivale a aprobación odontológica independiente.'
            revisiones.append({'caso_id':c['id'],'variante_id':v['id'],'pregunta':c['pregunta'],
                'respuesta_revisada':publica,'origen':c['origen'],'versiones_observadas':c['versiones_observadas'],
                'dictamen_asistido':dictamen,'nota':nota,'evaluacion_profesional_independiente':None})
    conteos = dict(Counter(r['dictamen_asistido'] for r in revisiones))
    destino.mkdir()
    salida = {'fecha_utc':datetime.now(timezone.utc).isoformat(),'tipo':'revision_documental_asistida_por_IA',
        'revisor':'Asistente de desarrollo; sin atribución de acreditación odontológica',
        'independencia_clinica':False,'inferencia_rag_nueva_para_esta_tabla':False,
        'archivo_fuente':p.as_posix(),'sha256_fuente':hashlib.sha256(p.read_bytes()).hexdigest(),
        'fuentes_de_contraste':FUENTES,'conteos':conteos,'revisiones':revisiones}
    (destino/'Evaluaciones_IA.json').write_text(json.dumps(salida,ensure_ascii=False,indent=2),encoding='utf-8')
    lineas = ['# Revisión documental odontológica asistida por IA', '',
        '**No es una revisión odontológica profesional ni independiente.** Se examinan 90 preguntas y sus 90 variantes públicas históricas. '
        'La lectura la realiza el mismo asistente que desarrolla el sistema; no hay cegamiento ni reserva nueva. '
        'No se completan ni se firman las evaluaciones profesionales del paquete.', '',
        'Se contrastaron preguntas, respuestas, citas y contexto completo del [paquete](../Paquete_Revision_Odontologica_v1/Indice.md), '
        'y se consultaron las fuentes oficiales indicadas abajo. No se asignan puntuaciones clínicas ni se declara aprobada la aplicación.', '',
        '## Resultado de la lectura', '', '| Clasificación de lectura | Variantes |', '| --- | ---: |']
    for k,n in conteos.items(): lineas.append(f'| {k} | {n} |')
    lineas += ['', 'La categoría «sin discrepancia documental identificada» significa que esta lectura no encontró una incompatibilidad '
        'con los textos revisados. No garantiza exhaustividad ni sustituye la evaluación profesional. '
        'Las observaciones de claridad y certeza se conservan; no se convierten en aprobaciones por pasar el contrato.', '',
        '## Hallazgo de alcance T09', '',
        'La respuesta histórica dice que el flúor puede revertir las caries sin nombrar etapa, aunque su cita sí limita la afirmación. '
        'El NIDCR distingue el daño temprano, susceptible de detención o reversión, de una cavidad formada que necesita otro manejo. '
        '[Fuente S1](https://www.nidcr.nih.gov/health-info/tooth-decay). '
        'El primer recorrido real conservó este hallazgo: 25/26 controles, con fallo únicamente en alcance del flúor. '
        'Su corrección se evalúa y registra aparte; esta tabla no reescribe la respuesta histórica.', '',
        '## Observaciones restantes', '']
    for id,nota in OBSERVACIONES.items(): lineas.append(f'- **{id}:** {nota}')
    lineas += ['', '## Contraste por tema', '',
        '- Caries: las explicaciones de ácidos, esmalte y fase inicial deben mantener el alcance temporal; no convertir una opción general en tratamiento individual. [NIDCR](https://www.nidcr.nih.gov/health-info/tooth-decay).',
        '- Encías y sarro: los textos distinguen placa, cálculo y enfermedad gingival; la higiene y la limpieza profesional tienen funciones diferentes. [NIDCR, higiene oral](https://www.nidcr.nih.gov/health-info/oral-hygiene), [enfermedad periodontal](https://www.nidcr.nih.gov/health-info/gum-disease).',
        '- Agenesia: la falta de desarrollo no equivale a una extracción; la valoración individual requiere examen y puede requerir radiografía. [NHS](https://www.guysandstthomas.nhs.uk/health-information/hypodontia).',
        '- Color dental: hay factores de cambio de color de distinta procedencia; no inferir una causa individual desde una categoría o una fotografía del clasificador. [MedlinePlus](https://medlineplus.gov/ency/article/003065.htm).',
        '- Lesiones: las aftas y el herpes labial son diferentes; conservar las diferencias de causa, contagio y alcance de la explicación general. [NIDCR](https://www.nidcr.nih.gov/health-info/fever-blisters-canker-sores).', '',
        '## Registro por pregunta', '', '| Caso | Resultado de lectura | Observación |', '| --- | --- | --- |']
    for r in revisiones:
        id=r['caso_id'];nota=r['nota'].replace('|','\\|')
        lineas.append(f'| [{id}](../Paquete_Revision_Odontologica_v1/Casos/{id}.md) | {r["dictamen_asistido"]} | {nota} |')
    lineas += ['', '## Disposición', '',
        'Se entrega la revisión asistida y se mantiene pendiente el dictamen de un odontólogo identificado. '
        'Las fuentes web se usan para contraste documental, no se incorporan automáticamente al corpus ni al modelo. '
        'El paquete mezcla versiones históricas explícitas: no es una nueva evaluación clínica de la versión actual. '
        'Las abstenciones no se califican como pruebas de ausencia de enfermedad, y las fuentes no acreditan el rendimiento del clasificador.', '']
    (destino/'Informe.md').write_text('\n'.join(lineas),encoding='utf-8')
    print(json.dumps({'variantes':len(revisiones),'conteos':conteos,'profesional_independiente':False},ensure_ascii=True))


if __name__ == '__main__': main()
