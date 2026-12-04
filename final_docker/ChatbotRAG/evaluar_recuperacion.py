"""Evaluación de recuperación real, sin generar respuestas ni descargar modelos.

Desde la raíz:
    Backend/.venv/Scripts/python.exe -m final_docker.ChatbotRAG.evaluar_recuperacion --comparar-head

Los IDs relevantes se usan exclusivamente para puntuar, nunca para buscar.
Se mide si aparece al menos un fragmento anotado en los tres primeros y en el
contexto completo (hasta seis fragmentos/1800 tokens para cuidados). No mide calidad clínica
ni asegura cobertura de toda la pregunta. Es una muestra de desarrollo pequeña.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter

from .chat_terminal import BuscadorDental, VERSION_BUSQUEDA

CARPETA = Path(__file__).resolve().parent


def leer_casos():
    casos = json.loads((CARPETA / "casos_recuperacion.json").read_text(encoding="utf-8"))
    for q in json.loads((CARPETA / "preguntas_evaluacion.json").read_text(encoding="utf-8")):
        if q["respondible"]:
            casos.append({"id": q["id"], "pregunta": q["pregunta"], "categoria_modelo": "Caries",
                          "relevantes": q["fragmentos_relevantes"]})
    for q in json.loads((CARPETA / "casos_preguntas_publicadas.json").read_text(encoding="utf-8")):
        if q["informacion_suficiente_esperada"]:
            casos.append({"id": q["id"], "pregunta": q["pregunta"], "categoria_modelo": q["categoria_modelo"],
                          "relevantes": q["fragmentos_ids"]})
    return casos


def evaluar(buscador, casos):
    resultados = []
    for caso in casos:
        buscador.categoria = caso["categoria_modelo"]
        inicio = perf_counter()
        fragmentos = buscador.buscar(caso["pregunta"])
        ids = [f["id"] for f in fragmentos]
        resultados.append({**caso, "recuperados": ids,
                           "acierto_top3": bool(set(ids[:3]) & set(caso["relevantes"])),
                           "acierto": bool(set(ids) & set(caso["relevantes"])),
                           "segundos": perf_counter() - inicio})
    return {"aciertos": sum(r["acierto"] for r in resultados),
            "aciertos_top3": sum(r["acierto_top3"] for r in resultados),
            "total": len(resultados), "casos": resultados}


def referencia_head(buscador):
    fuente = subprocess.run(["git", "show", "HEAD:final_docker/ChatbotRAG/chat_terminal.py"],
                            cwd=CARPETA, check=True, capture_output=True).stdout
    espacio = {"__name__": "rag_referencia", "__file__": str(CARPETA / "chat_terminal.py"),
               "__package__": "final_docker.ChatbotRAG"}
    exec(compile(fuente, "chat_terminal_HEAD.py", "exec"), espacio)
    clase = espacio["BuscadorDental"]
    class ModeloCompartido:
        tokenizer = buscador.modelo.tokenizer
        max_seq_length = buscador.modelo.max_seq_length

        def encode(self, textos, **opciones):
            if len(textos) == len(buscador.fragmentos) and textos[0].startswith("passage: "):
                return buscador.vectores
            return buscador.modelo.encode(textos, **opciones)

    # Compartir los embeddings, pero reconstruir el índice léxico con el código
    # de referencia para no atribuirle las mejoras de la versión nueva.
    referencia = clase(modelo=ModeloCompartido())
    return referencia, espacio["VERSION_BUSQUEDA"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--comparar-head", action="store_true")
    parser.add_argument("--salida", type=Path, help="Guardar informe nuevo, sin sobrescribir archivos.")
    args = parser.parse_args()
    if args.salida and args.salida.exists():
        parser.error("El informe indicado ya existe; elige otra ruta.")
    buscador = BuscadorDental(solo_local=True)
    casos = leer_casos()
    informe = {"version_busqueda": VERSION_BUSQUEDA,
               "sha256_corpus": hashlib.sha256((CARPETA / "fragmentos/corpus_dental.json").read_bytes()).hexdigest(),
               "alcance": "Muestra de desarrollo; relevancias no exhaustivas, sin validación clínica.",
               "actual": evaluar(buscador, casos)}
    if args.comparar_head:
        referencia, version = referencia_head(buscador)
        informe["version_referencia"] = version
        informe["referencia"] = evaluar(referencia, casos)
        antes = {r["id"]: r for r in informe["referencia"]["casos"]}
        informe["regresiones"] = [r["id"] for r in informe["actual"]["casos"]
                                   if antes[r["id"]]["acierto"] and not r["acierto"]]
        informe["regresiones_top3"] = [r["id"] for r in informe["actual"]["casos"]
                                       if antes[r["id"]]["acierto_top3"] and not r["acierto_top3"]]
        print("Referencia:", informe["referencia"]["aciertos"], "/", len(casos), flush=True)
        print("Regresiones:", informe["regresiones"], flush=True)
        print("Regresiones top3:", informe["regresiones_top3"], flush=True)
    print("Actual:", informe["actual"]["aciertos"], "/", len(casos), flush=True)
    for r in informe["actual"]["casos"]:
        print(r["id"], r["acierto"], r["recuperados"], flush=True)
    if args.salida:
        args.salida.parent.mkdir(parents=True, exist_ok=True)
        with args.salida.open("x", encoding="utf-8") as archivo:
            json.dump(informe, archivo, ensure_ascii=False, indent=2)


if __name__ == "__main__":
    main()
