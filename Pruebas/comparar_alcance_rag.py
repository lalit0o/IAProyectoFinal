"""Piloto pareado de redacción: alcance y rasgo definitorio, sin modificar producción."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from fastapi import HTTPException
from Backend.chat import respuesta_publica
from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
from final_docker.ChatbotRAG.comparar_abstenciones import ContextoFijo

RAIZ = Path(__file__).resolve().parents[1]


def candidata(original):
    cambio = original.replace(
        "Cuando informacion_suficiente es true, responde exactamente a lo preguntado.",
        "Cuando informacion_suficiente es true, responde exactamente a lo preguntado.\n"
        "Si pregunta por causas, explica factores; no sustituyas la explicación por\n"
        "una definición del término. Si los fragmentos describen solo un tipo de\n"
        "casos, presenta esos datos como ejemplos o limita la respuesta a ese tipo;\n"
        "no los presentes como una explicación exhaustiva de todos los casos.\n"
        "En una definición, expresa el rasgo que distingue el concepto antes que\n"
        "los recuentos: un número de elementos no sustituye al rasgo definitorio.")
    cambio = cambio.replace(
        "Si un límite numérico varía entre fuentes, identifica ambos criterios con citas.",
        "Si usas un límite numérico y varía entre fuentes, identifica ambos criterios\n"
        "con citas. Si la pregunta no pide cantidades, puedes omitir esas cifras y\n"
        "priorizar el concepto compartido por las fuentes.")
    assert cambio != original
    return cambio


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+", default=["I17", "T03"])
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if args.salida.exists():
        parser.error("Usa una salida nueva")
    referencia = RAIZ / "final_docker/ChatbotRAG/resultados/bateria_ampliada_v13_corregida.json"
    base = json.loads(referencia.read_text(encoding="utf-8"))
    casos = {c["id"]: c for c in base["casos_congelados"]}
    if set(args.ids) - casos.keys():
        parser.error("ID no incluido en la batería congelada")
    contextos = {r["id"]: r["consulta"]["fragmentos"] for r in base["registros"] if r["repeticion"] == 1}
    instrucciones = {"antes": g.INSTRUCCIONES, "candidata": candidata(g.INSTRUCCIONES)}
    informe = {"plan": "PT-RAG-001", "fecha_inicio_utc": datetime.now(timezone.utc).isoformat(),
        "estado": "en_curso", "referencia": str(referencia.relative_to(RAIZ)),
        "sha256_referencia": hashlib.sha256(referencia.read_bytes()).hexdigest(),
        "modelo": next(m for m in g.api('/tags')['models'] if m['name'] == chat.MODELO_RESPUESTA),
        "opciones": {**g.OPCIONES, "num_predict": 768}, "variantes": instrucciones,
        "sha256_variantes": {k: hashlib.sha256(v.encode()).hexdigest() for k,v in instrucciones.items()},
        "alcance": "Comparación de desarrollo con contextos fijos. La variante se activa solo en este proceso; no hay aprobación clínica ni cambio del servidor.",
        "pares": []}
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    with args.salida.open("x", encoding="utf-8") as f:
        json.dump(informe, f, ensure_ascii=False)
    for id in args.ids:
        c = casos[id]
        for rep in range(1,4):
            par = {"id": id, "repeticion": rep, "caso": c, "contexto": contextos[id]}
            for nombre, texto in instrucciones.items():
                inicio = perf_counter()
                r = {}
                try:
                    with patch.object(g, "INSTRUCCIONES", texto):
                        consulta = chat.responder(c["pregunta"], ContextoFijo(c["pregunta"],c["categoria"],contextos[id]), revisar_abstenciones=False)
                    r["consulta"] = consulta
                    publica = respuesta_publica(consulta,c["categoria"]).model_dump()
                    r.update({"publica": publica, "status_publicacion": 200,
                        "coincide_suficiencia": publica["informacion_suficiente"] == c["esperada"]})
                except HTTPException as error:
                    r.update({"status_publicacion": error.status_code, "error": error.detail, "coincide_suficiencia": False})
                except Exception as error:
                    r.update({"status_publicacion": None, "error": f"{type(error).__name__}: {error}", "coincide_suficiencia": False})
                r["segundos"] = perf_counter() - inicio
                par[nombre] = r
                print(id, rep, nombre, r["status_publicacion"], r["coincide_suficiencia"], flush=True)
            informe["pares"].append(par)
            args.salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding="utf-8")
    informe["estado"] = "completa"
    informe["fecha_fin_utc"] = datetime.now(timezone.utc).isoformat()
    informe["resumen"] = {k:{"ensayos":len(informe["pares"]),"coinciden":sum(p[k]["coincide_suficiencia"] for p in informe["pares"])} for k in instrucciones}
    informe["regresiones_funcionales"] = [{"id":p["id"],"repeticion":p["repeticion"]} for p in informe["pares"] if p["antes"]["coincide_suficiencia"] and not p["candidata"]["coincide_suficiencia"]]
    args.salida.write_text(json.dumps(informe,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(informe["resumen"]),flush=True)


if __name__ == "__main__":
    main()
