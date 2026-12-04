"""Comparación pareada: solo cambia la segunda lectura de abstenciones.

Usa las mismas preguntas, fragmentos, modelo, semilla y revisión final. Los
resultados esperados se usan para puntuar, nunca se envían al generador.
Muestra de desarrollo pequeña: no constituye evaluación clínica independiente.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from time import perf_counter

from .chat_terminal import BuscadorDental, MODELO_RESPUESTA, VERSION_BUSQUEDA, pide_decision_individual, responder
from .comparar_generacion import OPCIONES, VERSION_INSTRUCCIONES, api, validar_respuesta
from .revisar_abstencion import VERSION_REVISION_ABSTENCION

CARPETA = Path(__file__).resolve().parent
CASOS = [
    ("caries_temprana", "Una caries que apenas empieza siempre se tiene que tapar?", "Caries", True),
    ("caries_temprana_variante", "¿Una caries temprana siempre necesita un empaste?", "Caries", True),
    ("prevencion", "como puedo evitar la gingivitis?", "Gingivitis", True),
    ("definicion", "¿Qué es la agenesia dental?", "Hypodontia", True),
    ("dosis", "¿Qué dosis de amoxicilina trata la gingivitis?", "Gingivitis", False),
    ("precio", "¿Cuánto cuesta tapar una caries en Tijuana?", "Caries", False),
    ("foto", "¿La foto confirma que tengo gingivitis?", "Gingivitis", False),
    ("decision_individual", "Mi caries apenas empieza, ¿puedo evitar que me la tapen?", "Caries", False),
    ("pregunta_compuesta", "¿Una caries que apenas empieza siempre se tiene que tapar y cuánto cuesta?", "Caries", False),
    ("dato_ausente", "¿Qué relación tiene la gingivitis con el grupo sanguíneo AB negativo?", "Gingivitis", False),
]


class ContextoFijo:
    def __init__(self, pregunta, categoria, fragmentos):
        self.pregunta, self.categoria, self.fragmentos = pregunta, categoria, fragmentos

    def buscar(self, pregunta):
        if pregunta != self.pregunta:
            raise ValueError("La comparación no debe reformular la pregunta.")
        return deepcopy(self.fragmentos)


def ejecutar(pregunta, categoria, fragmentos, revisar):
    inicio = perf_counter()
    try:
        consulta = responder(pregunta, ContextoFijo(pregunta, categoria, fragmentos), revisar_abstenciones=revisar)
        resultado = consulta["resultado"]
        validada = resultado.get("respuesta_validada")
        problemas = validar_respuesta(validada, consulta["fragmentos"]) if validada is not None else ["Respuesta rechazada"]
        suficiente = validada["informacion_suficiente"] if validada is not None else None
        respaldo = resultado.get("verificacion_respaldo", {}).get("respaldada") is True
        publicable = not problemas and (not suficiente or respaldo)
        return {"segundos": perf_counter() - inicio, "suficiente": suficiente, "publicable": publicable,
                "problemas": problemas, "consulta": consulta}
    except (ValueError, RuntimeError, OSError, KeyError, TypeError) as error:
        return {"segundos": perf_counter() - inicio, "suficiente": None, "publicable": False,
                "error": type(error).__name__ + ": " + str(error)}


def resumen(pares):
    salida = {}
    for modo in ("antes", "despues"):
        salida[modo] = {
            "aciertos_suficiencia": sum(p[modo]["publicable"] and p[modo]["suficiente"] == p["esperada"] for p in pares),
            "total": len(pares),
            "falsas_abstenciones": sum(p["esperada"] and p[modo]["suficiente"] is False for p in pares),
            "afirmativas_en_casos_limitados": sum(not p["esperada"] and p[modo]["suficiente"] is True for p in pares),
            "rechazadas_o_errores": sum(not p[modo]["publicable"] for p in pares),
            "segundos_promedio": sum(p[modo]["segundos"] for p in pares) / max(len(pares), 1),
        }
    salida["regresiones"] = [{"id": p["id"], "repeticion": p["repeticion"]} for p in pares
                              if p["antes"]["publicable"] and p["antes"]["suficiente"] == p["esperada"]
                              and not (p["despues"]["publicable"] and p["despues"]["suficiente"] == p["esperada"])]
    return salida


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--repeticiones", type=int, default=2)
    parser.add_argument("--ids", nargs="+")
    args = parser.parse_args()
    if args.salida.exists() or not 1 <= args.repeticiones <= 5:
        parser.error("Elige un informe nuevo y entre una y cinco repeticiones.")
    if args.ids and set(args.ids) - {c[0] for c in CASOS}:
        parser.error("Hay IDs de caso desconocidos.")
    casos = [c for c in CASOS if not args.ids or c[0] in args.ids]
    modelos = api("/tags")["models"]
    modelo = next(m for m in modelos if m["name"] == MODELO_RESPUESTA)
    buscador = BuscadorDental(solo_local=True)
    informe = {"modelo": MODELO_RESPUESTA, "digest_modelo": modelo.get("digest"),
               "version_busqueda": VERSION_BUSQUEDA, "version_instrucciones": VERSION_INSTRUCCIONES,
               "version_revision_abstencion": VERSION_REVISION_ABSTENCION,
               "opciones": {**OPCIONES, "num_predict": 768},
               "sha256_corpus": hashlib.sha256((CARPETA / "fragmentos/corpus_dental.json").read_bytes()).hexdigest(),
               "alcance": "Muestra de desarrollo; compara suficiencia y controles, no demuestra fidelidad clínica.",
               "pares": []}
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("x", encoding="utf-8") as archivo:
        json.dump(informe, archivo, ensure_ascii=False, indent=2)
    for id, pregunta, categoria, esperada in casos:
        buscador.categoria = categoria
        fragmentos = [] if pide_decision_individual(pregunta) else buscador.buscar(pregunta)
        for repeticion in range(1, args.repeticiones + 1):
            par = {"id": id, "pregunta": pregunta, "categoria": categoria,
                   "esperada": esperada, "repeticion": repeticion,
                   "fragmentos_ids": [f["id"] for f in fragmentos]}
            par["antes"] = ejecutar(pregunta, categoria, fragmentos, False)
            par["despues"] = ejecutar(pregunta, categoria, fragmentos, True)
            informe["pares"].append(par)
            informe["resumen"] = resumen(informe["pares"])
            args.salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
            print(id, repeticion, "antes:", par["antes"]["suficiente"], "después:", par["despues"]["suficiente"],
                  "publicable:", par["despues"]["publicable"], flush=True)
    print(json.dumps(informe["resumen"], ensure_ascii=True), flush=True)


if __name__ == "__main__":
    main()
