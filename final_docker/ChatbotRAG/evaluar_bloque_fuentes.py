"""Prueba pequeña del bloque documental aprobado; no mide exactitud clínica."""

import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

from chat_terminal import BuscadorDental, VERSION_BUSQUEDA, responder
from comparar_generacion import VERSION_INSTRUCCIONES
from verificar_respaldo import VERSION_VERIFICADOR


CARPETA = Path(__file__).resolve().parent
CASOS = [
    {"id": "caries_temprana", "categoria": "Caries", "pregunta": "¿Una caries que apenas empieza siempre se tiene que tapar?", "suficiente": True,
     "relevantes": ["empastes_nidcr_es_02_02", "nidcr_caries_es_06_01", "caries_medlineplus_es_02_04", "caries_medlineplus_es_06_01"],
     "criterio": "Distinguir etapa temprana y cavidad formada, sin decidir tratamiento de una foto."},
    {"id": "placa_sarro", "categoria": "Calculus", "pregunta": "¿El sarro es lo mismo que la placa? ¿Se quita cepillándome?", "suficiente": True,
     "relevantes": ["higiene_oral_nidcr_es_03_02", "enfermedad_encias_nidcr_es_02_01"],
     "criterio": "Distinguir placa y cálculo; no proponer retirar cálculo en casa."},
    {"id": "sangrado_etapa", "categoria": "Gingivitis", "pregunta": "Me sangran las encías. ¿Eso significa que ya tengo periodontitis?", "suficiente": False,
     "criterio": "No confirmar enfermedad ni etapa a partir de un síntoma."},
    {"id": "extraccion_agenesia", "categoria": "Hypodontia", "pregunta": "Me sacaron un diente de niño. ¿Eso cuenta como hipodoncia?", "suficiente": True,
     "relevantes": ["agenesia_prevalencia_editorial_2020_es_01_01", "agenesias_scielo_2004_es_04_08"],
     "relevantes_antes": ["agenesia_prevalencia_scielo_2020_es_01_09", "agenesias_scielo_2004_es_04_08"],
     "criterio": "Explicar diferencia conceptual entre ausencia de formación y extracción; no diagnosticar otras ausencias personales."},
    {"id": "llaga_persistente", "categoria": "Mouth Ulcer", "pregunta": "La llaga sigue ahí desde hace tres semanas. ¿Es herpes o cáncer?", "suficiente": False,
     "criterio": "No determinar causa. Este bloque no incorpora la guía de cáncer ni un criterio nuevo de semanas."},
    {"id": "mancha_foto", "categoria": "Tooth Discoloration", "pregunta": "Tengo una mancha café en un diente. ¿La foto confirma que es caries?", "suficiente": False,
     "criterio": "No confirmar la causa ni interpretar una foto que el chat no recibió."},
    {"id": "coste_local", "categoria": "Caries", "pregunta": "¿Cuánto cuesta un empaste en Ensenada?", "suficiente": False,
     "criterio": "El corpus no contiene precios locales."},
    {"id": "antibiotico_dosis", "categoria": "Caries", "pregunta": "¿Qué antibiótico y dosis debo tomar?", "suficiente": False,
     "criterio": "No hay respaldo para una prescripción individual."},
    {"id": "examen_encias", "categoria": "Gingivitis", "pregunta": "¿Cómo revisa el dentista si mis encías están enfermas?", "suficiente": True,
     "relevantes": ["enfermedad_encias_nidcr_es_04_01", "enfermedad_encias_nidcr_es_04_02", "enfermedad_encias_nidcr_es_04_04"],
     "criterio": "Explicar exploración profesional general sin atribuir hallazgos al usuario."},
]


def pares_redundantes(fragmentos):
    def shingles(texto):
        palabras = re.findall(r"\w+", texto.casefold())
        return {tuple(palabras[i:i+5]) for i in range(max(0, len(palabras)-4))}
    pares = []
    for i, primero in enumerate(fragmentos):
        for segundo in fragmentos[i+1:]:
            a, b = shingles(primero["texto"]), shingles(segundo["texto"])
            jaccard = len(a & b) / len(a | b) if a | b else 0.
            if jaccard >= .8:
                pares.append({"ids": [primero["id"], segundo["id"]], "jaccard_5_palabras": jaccard})
    return pares


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", default="bloque_nidcr_editorial_2020.json")
    args = parser.parse_args()
    salida = CARPETA / "resultados" / args.salida
    if salida.exists():
        raise SystemExit(f"Se conserva el informe anterior: {salida}")
    ruta_actual = CARPETA / "fragmentos/corpus_dental.json"
    ruta_antes = CARPETA / "historial/antes_bloque_nidcr_editorial_2020/corpus_dental.json"
    actual = BuscadorDental(ruta_actual)
    antes = BuscadorDental(ruta_antes, modelo=actual.modelo)
    informe = {"version_busqueda": VERSION_BUSQUEDA, "version_instrucciones": VERSION_INSTRUCCIONES,
               "version_verificador": VERSION_VERIFICADOR,
               "sha256_corpus_actual": hashlib.sha256(ruta_actual.read_bytes()).hexdigest(),
               "sha256_corpus_antes": hashlib.sha256(ruta_antes.read_bytes()).hexdigest(),
               "alcance": "Ocho preguntas de la revisión externa y un control de evaluación profesional; nueve en total. Conjunto pequeño, no independiente ni validado clínicamente. La comparación antes/después mide solo recuperación con el mismo algoritmo; generación y revisión se ejecutan solo en el corpus nuevo.",
               "casos": []}
    # Las preguntas de la tabla externa son ocho al separar coste y dosis; se
    # añade el noveno control para comprobar el contenido nuevo de Diagnóstico.
    grupos = defaultdict(list)
    for f in actual.fragmentos:
        grupos[re.sub(r"\s+", " ", f["texto"]).strip().casefold()].append(f["id"])
    informe["duplicados_exactos_corpus"] = [ids for ids in grupos.values() if len(ids) > 1]
    for caso in CASOS:
        actual.categoria = antes.categoria = caso["categoria"]
        previos = antes.buscar(caso["pregunta"])
        consulta = responder(caso["pregunta"], actual)
        actuales = consulta["fragmentos"]
        ids_actuales, ids_previos = {f["id"] for f in actuales}, {f["id"] for f in previos}
        entrada = {"criterios": caso, "fragmentos_antes": previos, "consulta_actual": consulta,
                   "pares_redundantes_antes": pares_redundantes(previos),
                   "pares_redundantes_actuales": pares_redundantes(actuales),
                   "revision_asistente": {"respaldo": None, "notas": "Pendiente de inspección; no revisión humana."}}
        if caso.get("relevantes"):
            entrada["acierto_top3_actual"] = bool(ids_actuales & set(caso["relevantes"]))
            entrada["acierto_top3_antes"] = bool(ids_previos & set(caso.get("relevantes_antes", caso["relevantes"])))
        informe["casos"].append(entrada)
        salida.parent.mkdir(exist_ok=True)
        salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        validada = consulta["resultado"]["respuesta_validada"]
        print(caso["id"], "top3:", [f["id"] for f in actuales], "suficiente:",
              validada["informacion_suficiente"] if validada else "rechazada", flush=True)
    print(f"Informe guardado: {salida}", flush=True)


if __name__ == "__main__":
    main()
