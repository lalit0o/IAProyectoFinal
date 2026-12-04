"""Compara recuperación con preguntas y fragmentos comunes, sin generar respuestas.

Ejecutar desde la raíz:
    python final_docker/ChatbotRAG/comparar_busqueda.py

La primera ejecución descarga los modelos. La prueba se realiza en CPU.
Si un texto excede el límite de algún modelo, se detiene antes de puntuar:
primero debemos revisar la división en fragmentos y sus etiquetas relevantes.
"""

import json
import platform
from importlib.metadata import version
from pathlib import Path
from statistics import median
from time import perf_counter

import numpy as np
from sentence_transformers import SentenceTransformer


CARPETA = Path(__file__).resolve().parent
CANDIDATOS = {
    "e5": "intfloat/multilingual-e5-small",
    "minilm": "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
}


def leer_json(ruta: Path):
    return json.loads(ruta.read_text(encoding="utf-8"))


def texto_entrada(nombre: str, texto: str, pregunta: bool) -> str:
    # E5 requiere estos prefijos, también para textos en español.
    if nombre == "e5":
        return ("query: " if pregunta else "passage: ") + texto
    return texto


def revisar_longitudes(modelos, fragmentos, preguntas) -> list[dict]:
    revision = []
    for nombre, modelo in modelos.items():
        entradas = [
            (f["id"], f["texto"], False) for f in fragmentos
        ] + [
            (p["id"], p["pregunta"], True) for p in preguntas
        ]
        for identificador, texto, es_pregunta in entradas:
            entrada = texto_entrada(nombre, texto, es_pregunta)
            # Contamos tokens especiales y prefijos, sin truncar el texto.
            tokens = len(modelo.tokenizer.encode(entrada, truncation=False))
            revision.append({
                "modelo": nombre,
                "id": identificador,
                "tokens": tokens,
                "limite": modelo.max_seq_length,
                "excede_limite": tokens > modelo.max_seq_length,
            })
    return revision


def evaluar(nombre, modelo, fragmentos, preguntas) -> dict:
    textos = [texto_entrada(nombre, f["texto"], False) for f in fragmentos]
    inicio = perf_counter()
    vectores = modelo.encode(textos, normalize_embeddings=True, show_progress_bar=False)
    tiempo_indice = perf_counter() - inicio

    # Calentamiento fuera de la medición de las preguntas.
    modelo.encode(
        [texto_entrada(nombre, preguntas[0]["pregunta"], True)],
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    resultados = []
    for pregunta in preguntas:
        entrada = texto_entrada(nombre, pregunta["pregunta"], True)
        tiempos = []
        for _ in range(3):
            inicio = perf_counter()
            vector = modelo.encode(
                [entrada], normalize_embeddings=True, show_progress_bar=False
            )[0]
            # Con vectores normalizados, el producto equivale al coseno.
            similitudes = vectores @ vector
            indices = np.argsort(-similitudes, kind="stable")[:3]
            tiempos.append((perf_counter() - inicio) * 1000)

        mejores = [
            {
                "id": fragmentos[int(i)]["id"],
                "seccion": fragmentos[int(i)]["seccion"],
                "similitud": float(similitudes[i]),
            }
            for i in indices
        ]
        ids = {f["id"] for f in mejores}
        acierto = (
            bool(ids.intersection(pregunta["fragmentos_relevantes"]))
            if pregunta["respondible"] else None
        )
        resultados.append({
            **pregunta,
            "top_3": mejores,
            "hit_at_3": acierto,
            "tiempos_ms": tiempos,
            "mediana_ms": median(tiempos),
        })
        estado = "SIN RESPUESTA EN LA FUENTE" if acierto is None else (
            "ACIERTO" if acierto else "FALLO"
        )
        print(f"\n[{nombre}] {pregunta['pregunta']} — {estado}")
        for f in mejores:
            print(f"  {f['id']} | {f['seccion']} | {f['similitud']:.4f}")

    resumen = {}
    for grupo in ("total", "directa", "parafrasis"):
        casos = [r for r in resultados if r["respondible"] and (
            grupo == "total" or r["tipo"] == grupo
        )]
        aciertos = sum(r["hit_at_3"] for r in casos)
        resumen[grupo] = {
            "aciertos": aciertos,
            "preguntas": len(casos),
            "hit_at_3": aciertos / len(casos) if casos else None,
        }

    return {
        "modelo": CANDIDATOS[nombre],
        "limite_tokens": modelo.max_seq_length,
        "indexacion_segundos": tiempo_indice,
        "mediana_busqueda_ms": median(r["mediana_ms"] for r in resultados),
        "resumen": resumen,
        "preguntas": resultados,
    }


def main() -> None:
    fragmentos = leer_json(CARPETA / "fragmentos" / "caries_nidcr.json")
    preguntas = leer_json(CARPETA / "preguntas_evaluacion.json")
    if not fragmentos or not preguntas:
        raise ValueError("Los archivos de fragmentos y preguntas no pueden estar vacíos.")
    ids = {f["id"] for f in fragmentos}
    for p in preguntas:
        if not set(p["fragmentos_relevantes"]).issubset(ids):
            raise ValueError(f"Referencias inexistentes en {p['id']}.")
        if p["respondible"] != bool(p["fragmentos_relevantes"]):
            raise ValueError(f"Etiquetas inconsistentes en {p['id']}.")

    modelos = {}
    cargas = {}
    for nombre, identificador in CANDIDATOS.items():
        print(f"Cargando {identificador} en CPU...", flush=True)
        inicio = perf_counter()
        modelos[nombre] = SentenceTransformer(identificador, device="cpu")
        cargas[nombre] = perf_counter() - inicio

    salida = CARPETA / "resultados"
    salida.mkdir(parents=True, exist_ok=True)
    revision = revisar_longitudes(modelos, fragmentos, preguntas)
    (salida / "revision_longitudes.json").write_text(
        json.dumps(revision, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    excesos = [r for r in revision if r["excede_limite"]]
    if excesos:
        for r in excesos:
            print(f"{r['modelo']}: {r['id']} tiene {r['tokens']} tokens; límite {r['limite']}.")
        raise SystemExit(
            "Comparación detenida: debemos dividir los textos largos y revisar sus "
            "fragmentos relevantes para ambos modelos. Consulta resultados/revision_longitudes.json."
        )

    resultados = {
        "equipo": {
            "sistema": platform.platform(),
            "procesador": platform.processor(),
            "python": platform.python_version(),
            "sentence_transformers": version("sentence-transformers"),
            "torch": version("torch"),
            "transformers": version("transformers"),
            "dispositivo": "cpu",
        },
        "carga_o_descarga_segundos": cargas,
        "fragmentos_utilizados": fragmentos,
        "comparacion": {},
    }
    for nombre, modelo in modelos.items():
        resultado = evaluar(nombre, modelo, fragmentos, preguntas)
        resultados["comparacion"][nombre] = resultado
        total = resultado["resumen"]["total"]
        print(f"\n{nombre}: Hit@3 = {total['aciertos']}/{total['preguntas']}")
        print(f"Mediana de búsqueda: {resultado['mediana_busqueda_ms']:.2f} ms")

    ruta = salida / "comparacion_busqueda.json"
    ruta.write_text(json.dumps(resultados, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResultados guardados en: {ruta}")


if __name__ == "__main__":
    main()
