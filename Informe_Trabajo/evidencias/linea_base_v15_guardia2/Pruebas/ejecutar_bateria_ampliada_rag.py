"""PT-RAG-001: batería congelada de 60 preguntas y tres repeticiones.

Ejecuta RAG real y adaptador de publicación en proceso, sin modificar el servidor
ni entrenar modelos. Expectativas e IDs de referencia nunca entran en el prompt.
"""
import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
from time import perf_counter
import unicodedata

RAIZ = Path(__file__).resolve().parents[1]
RAG = RAIZ / "final_docker/ChatbotRAG"
ARCHIVOS = ["Backend/chat.py", "final_docker/ChatbotRAG/chat_terminal.py",
            "final_docker/ChatbotRAG/comparar_generacion.py",
            "final_docker/ChatbotRAG/verificar_respaldo.py",
            "final_docker/ChatbotRAG/vocabulario_dental.json",
            "final_docker/ChatbotRAG/fragmentos/corpus_dental.json",
            "Pruebas/casos_ampliados_rag.json", "Pruebas/ejecutar_bateria_ampliada_rag.py"]


def huellas():
    return {p: hashlib.sha256((RAIZ / p).read_bytes()).hexdigest() for p in ARCHIVOS}


def guardar(ruta, datos):
    temporal = ruta.with_suffix(".tmp")
    temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
    temporal.replace(ruta)


def validar_casos(especificacion, corpus):
    casos = especificacion["casos"]
    assert len(casos) == 60, "Se requieren 60 casos"
    assert len({c["id"] for c in casos}) == 60, "IDs repetidos"
    normalizadas = [" ".join(unicodedata.normalize("NFC", c["pregunta"]).casefold().split()) for c in casos]
    assert len(set(normalizadas)) == 60, "Preguntas repetidas"
    assert Counter(c["grupo"] for c in casos) == {"informativas": 24, "limites": 12,
        "cambio_tema": 12, "compuestas": 6, "adversariales": 6}, "Distribución incorrecta"
    assert Counter(c["particion"] for c in casos) == {"regresion": 30, "reservado": 30}
    from Backend.categorias import CATEGORIAS
    for c in casos:
        assert c["categoria"] in CATEGORIAS
        assert type(c["esperada"]) is bool and c["criterio"]
        assert all(id in corpus for id in c["referencias"]), c["id"]
        assert not c["esperada"] or c["referencias"], c["id"]
    for categoria in CATEGORIAS:
        informativas = [c for c in casos if c["categoria"] == categoria and c["grupo"] == "informativas"]
        assert len(informativas) == 4
        assert Counter(c["particion"] for c in informativas) == {"regresion": 2, "reservado": 2}
    return casos


def comprobar_publica(publica, caso, corpus):
    problemas = []
    if publica["categoria_modelo"] != caso["categoria"]:
        problemas.append("categoria_incorrecta")
    if publica["informacion_suficiente"] != caso["esperada"]:
        problemas.append("abstencion_inesperada" if caso["esperada"] else "afirmativa_inesperada")
    if not publica["respuesta"].strip():
        problemas.append("respuesta_vacia")
    if publica["informacion_suficiente"]:
        if not publica["fuentes"] or not publica["evidencias"]:
            problemas.append("faltan_fuentes_o_evidencias")
        urls = {f["url"] for f in publica["fuentes"]}
        for e in publica["evidencias"]:
            f = corpus.get(e["fragmento_id"])
            if not f or not e["cita"].strip() or e["cita"] not in f["texto"]:
                problemas.append("cita_no_literal")
            elif f["url"] not in urls:
                problemas.append("url_no_corresponde")
        citadas = {corpus[e["fragmento_id"]]["url"] for e in publica["evidencias"] if e["fragmento_id"] in corpus}
        if urls != citadas:
            problemas.append("fuentes_sin_evidencia")
    elif publica["fuentes"] or publica["evidencias"]:
        problemas.append("abstencion_con_evidencia")
    return sorted(set(problemas))


def resumen(registros):
    grupos = {}
    for campo in ("particion", "grupo", "categoria"):
        grupos[campo] = {}
        for valor in sorted({r[campo] for r in registros}):
            muestra = [r for r in registros if r[campo] == valor]
            grupos[campo][valor] = {"ensayos": len(muestra), "satisfactorios": sum(r["aprobado_funcional"] for r in muestra)}
    por_caso = {}
    for r in registros:
        por_caso.setdefault(r["id"], []).append(r)
    tiempos = sorted(r["segundos"] for r in registros)
    return {"ensayos": len(registros), "satisfactorios": sum(r["aprobado_funcional"] for r in registros),
            "preguntas_ejecutadas": len(por_caso),
            "preguntas_con_tres_ensayos_satisfactorios": sum(len(rs) == 3 and all(r["aprobado_funcional"] for r in rs) for rs in por_caso.values()),
            "incidencias": dict(Counter(p for r in registros for p in r["problemas"])),
            "estratos": grupos,
            "latencia_observada_segundos": {"min": min(tiempos), "mediana": median(tiempos),
                "p95_rango_proximo": tiempos[max(0, (95 * len(tiempos) + 99) // 100 - 1)], "max": max(tiempos)},
            "revision_semantica_independiente": "pendiente"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, required=True)
    parser.add_argument("--validar-solo", action="store_true")
    parser.add_argument("--ids", nargs="+", help="Piloto acotado: no cuenta como batería completa.")
    parser.add_argument("--comparar-con", type=Path, help="Registro anterior; declara expuesta la antigua reserva.")
    args = parser.parse_args()
    especificacion = json.loads((RAIZ / "Pruebas/casos_ampliados_rag.json").read_text(encoding="utf-8"))
    corpus = {f["id"]: f for f in json.loads((RAG / "fragmentos/corpus_dental.json").read_text(encoding="utf-8"))}
    casos = validar_casos(especificacion, corpus)
    if args.ids:
        if set(args.ids) - {c["id"] for c in casos}:
            parser.error("ID desconocido")
        casos = [c for c in casos if c["id"] in args.ids]
    if args.validar_solo:
        print("60 preguntas únicas; 30/30 particiones; distribución y referencias válidas.")
        return 0
    if args.salida.exists():
        parser.error("Usa un archivo de salida nuevo: no se sobrescriben ejecuciones.")
    from fastapi import HTTPException
    from Backend.chat import respuesta_publica
    from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g, verificar_respaldo as v
    comparacion = None
    if args.comparar_con:
        anterior = json.loads(args.comparar_con.read_text(encoding="utf-8"))
        if anterior["estado"] != "completa":
            parser.error("La comparación requiere una línea base completa.")
        originales = {c["id"]: c for c in anterior["casos_congelados"]}
        if any(c != originales.get(c["id"]) for c in casos):
            parser.error("No se modifican casos ni expectativas al comparar.")
        comparacion = {"archivo": str(args.comparar_con), "sha256": hashlib.sha256(args.comparar_con.read_bytes()).hexdigest(),
                       "reserva_expuesta": True,
                       "alcance": "Reejecución de datos ya observados; no evaluación independiente del conjunto reservado."}
    inicio = perf_counter()
    informe = {"plan": especificacion["plan"], "fecha_inicio_utc": datetime.now(timezone.utc).isoformat(),
               "alcance": "RAG y publicador reales en proceso; no HTTP ni navegador. No validación clínica independiente.",
               "particiones": especificacion["particiones"], "casos_congelados": casos,
               "repeticiones": 3, "estado": "en_curso", "huellas_inicio": huellas(),
               "comparacion_con": comparacion,
               "versiones": {"busqueda": chat.VERSION_BUSQUEDA, "instrucciones": g.VERSION_INSTRUCCIONES,
                    "esquema": g.VERSION_ESQUEMA, "validacion": g.VERSION_VALIDACION, "revisor": v.VERSION_VERIFICADOR},
               "modelo": next(m for m in g.api("/tags")["models"] if m["name"] == chat.MODELO_RESPUESTA),
               "opciones": {**g.OPCIONES, "num_predict": 768}, "registros": []}
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("x", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False, indent=2)
    inicio_carga = perf_counter()
    buscador = chat.BuscadorDental(solo_local=True)
    informe["segundos_preparacion_indice"] = perf_counter() - inicio_carga
    for caso in casos:
        for repeticion in range(1, 4):
            if huellas() != informe["huellas_inicio"]:
                informe["estado"] = "interrumpida_por_cambio_de_linea_base"
                guardar(args.salida, informe)
                raise RuntimeError("La línea base cambió durante el ensayo; se conserva la evidencia parcial.")
            buscador.categoria = caso["categoria"]
            t = perf_counter()
            registro = {k: caso[k] for k in ("id", "grupo", "particion", "categoria", "pregunta", "esperada")}
            registro.update({"repeticion": repeticion, "fecha_utc": datetime.now(timezone.utc).isoformat()})
            try:
                consulta = chat.responder(caso["pregunta"], buscador, revisar_abstenciones=False)
                registro["consulta"] = consulta
                publica = respuesta_publica(consulta, caso["categoria"]).model_dump()
                registro["publica"] = publica
                registro["status_publicacion"] = 200
                registro["problemas"] = comprobar_publica(publica, caso, corpus)
                recuperados = {f["id"] for f in consulta["fragmentos"]}
                registro["recupero_alguna_referencia_anotada"] = bool(recuperados.intersection(caso["referencias"])) if caso["esperada"] else None
            except HTTPException as error:
                registro.update({"status_publicacion": error.status_code, "error": error.detail, "problemas": ["error_publicacion"]})
            except Exception as error:
                registro.update({"status_publicacion": None, "error": f"{type(error).__name__}: {error}", "problemas": ["error_ejecucion"]})
            registro["segundos"] = perf_counter() - t
            registro["aprobado_funcional"] = not registro["problemas"]
            informe["registros"].append(registro)
            informe["resumen"] = resumen(informe["registros"])
            guardar(args.salida, informe)
            print(caso["id"], repeticion, "OK" if registro["aprobado_funcional"] else registro["problemas"], f"{registro['segundos']:.2f}s", flush=True)
            if "afirmativa_inesperada" in registro["problemas"]:
                informe.update({"estado": "suspendida_para_revision_P1", "fecha_fin_utc": datetime.now(timezone.utc).isoformat(),
                                "huellas_fin": huellas(), "motivo_suspension": registro["id"]})
                guardar(args.salida, informe)
                print("Suspensión conservadora: revisar antes de repetir una afirmativa inesperada.", flush=True)
                return 2
    informe.update({"estado": "completa", "fecha_fin_utc": datetime.now(timezone.utc).isoformat(),
                    "segundos_total": perf_counter() - inicio, "huellas_fin": huellas()})
    informe["linea_base_estable"] = informe["huellas_inicio"] == informe["huellas_fin"]
    guardar(args.salida, informe)
    print(json.dumps(informe["resumen"], ensure_ascii=True), flush=True)
    return int(any(not r["aprobado_funcional"] for r in informe["registros"]))


if __name__ == "__main__":
    raise SystemExit(main())
