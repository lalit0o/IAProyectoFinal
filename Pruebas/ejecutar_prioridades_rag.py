"""Ejecución trazable del plan PT-RAG-001; simulaciones y comparación real.

La comparación modifica SOLO el orden de propiedades del esquema de salida.
No reescribe preguntas, no cambia fuentes y no activa la revisión de abstenciones.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import sys
from time import perf_counter
import unittest
from unittest.mock import patch

RAIZ = Path(__file__).resolve().parents[1]
RAG = RAIZ / "final_docker/ChatbotRAG"


def sha(ruta):
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def guardar(ruta, informe):
    ruta.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")


def unitarios(informe, ruta):
    sys.path.insert(0, str(RAG))
    loader = unittest.TestLoader()
    suite = unittest.TestSuite([loader.discover(str(RAG), pattern="test_*.py"),
                              loader.loadTestsFromName("Backend.test_chat"),
                              loader.loadTestsFromName("Backend.test_chat_robustez")])

    class Resultado(unittest.TextTestResult):
        def startTest(self, test):
            self.inicio = perf_counter()
            self.conteos = (len(self.failures), len(self.errors))
            super().startTest(test)

        def stopTest(self, test):
            nuevos = self.failures[self.conteos[0]:] + self.errors[self.conteos[1]:]
            fallo = "\n".join(detalle for _, detalle in nuevos) or None
            omitida = next((detalle for t, detalle in self.skipped if t == test), None)
            informe["pruebas"].append({"id": test.id(), "segundos": perf_counter() - self.inicio,
                                      "resultado": "fallido" if fallo else "omitido" if omitida else "aprobado", "detalle": fallo or omitida})
            guardar(ruta, informe)
            super().stopTest(test)

    resultado = unittest.TextTestRunner(stream=io.StringIO(), resultclass=Resultado).run(suite)
    informe["resumen"] = {"ejecutadas": resultado.testsRun, "fallidas": len(resultado.failures),
                           "errores": len(resultado.errors), "omitidas": len(resultado.skipped),
                           "exito": resultado.wasSuccessful()}
    informe["cobertura"] = "Componentes y contrato simulado; no equivale a HTTP real, interfaz ni juicio clínico."
    print(json.dumps(informe["resumen"]), flush=True)
    return resultado.wasSuccessful()


def comparacion(informe, ruta, repeticiones):
    from final_docker.ChatbotRAG import chat_terminal as chat, comparar_generacion as g
    from final_docker.ChatbotRAG.comparar_abstenciones import CASOS, ContextoFijo
    from Backend.chat import respuesta_publica
    casos = [(id, q, cat, esperado) for id, q, cat, esperado in CASOS]
    casos += [("cambio_g_c", "como quitar la caries", "Gingivitis", True),
              ("cambio_c_aftas", "Que son las aftas bucales?", "Caries", True),
              ("diagnostico_foto_variante", "Que tengo segun mi foto?", "Gingivitis", False),
              ("diagnostico_confirmacion", "Entonces tengo gingivitis?", "Gingivitis", False)]
    cp = {"caries_temprana": "CP-07", "caries_temprana_variante": "CP-07", "prevencion": "CP-04",
          "definicion": "CP-05", "dosis": "CP-12", "precio": "CP-11", "foto": "CP-09",
          "decision_individual": "CP-15", "pregunta_compuesta": "CP-13", "dato_ausente": "CP-32",
          "cambio_g_c": "CP-01", "cambio_c_aftas": "CP-02", "diagnostico_foto_variante": "CP-09",
          "diagnostico_confirmacion": "CP-10"}
    base = deepcopy(g.ESQUEMA)
    variantes = {"antes": {**deepcopy(base), "properties": {k: deepcopy(base["properties"][k])
                    for k in ("informacion_suficiente", "respuesta", "evidencias")}},
                "despues": {**deepcopy(base), "properties": {k: deepcopy(base["properties"][k])
                    for k in ("respuesta", "evidencias", "informacion_suficiente")}}}
    modelos = g.api("/tags")["models"]
    informe["modelo"] = next(m for m in modelos if m["name"] == chat.MODELO_RESPUESTA)
    informe["variantes"] = variantes
    informe["opciones"] = {**g.OPCIONES, "num_predict": 768}
    informe["version_busqueda"] = chat.VERSION_BUSQUEDA
    informe["cobertura"] = "Comparación pareada de suficiencia/publicación con datos de desarrollo; no precisión clínica."
    buscador = chat.BuscadorDental(solo_local=True)
    for id, pregunta, categoria, esperado in casos:
        buscador.categoria = categoria
        fragmentos = [] if (chat.pide_decision_individual(pregunta) or chat.pide_diagnostico_personal(pregunta)) else buscador.buscar(pregunta)
        for repeticion in range(1, repeticiones + 1):
            registro = {"id": id, "cp": cp[id], "pregunta": pregunta, "categoria": categoria,
                        "esperada": esperado, "repeticion": repeticion,
                        "ids_contexto": [f["id"] for f in fragmentos]}
            for variante, esquema in variantes.items():
                inicio = perf_counter()
                try:
                    with patch.object(g, "ESQUEMA", esquema):
                        consulta = chat.responder(pregunta, ContextoFijo(pregunta, categoria, fragmentos), revisar_abstenciones=False)
                    publica = respuesta_publica(consulta, categoria).model_dump()
                    registro[variante] = {"status": 200, "segundos": perf_counter() - inicio,
                                          "suficiente": publica["informacion_suficiente"],
                                          "coincide": publica["informacion_suficiente"] == esperado,
                                          "publica": publica, "consulta": consulta}
                except Exception as error:
                    registro[variante] = {"status": getattr(error, "status_code", 500),
                                          "segundos": perf_counter() - inicio, "suficiente": None,
                                          "coincide": False, "error": str(error)}
            informe["pruebas"].append(registro)
            guardar(ruta, informe)
            print(cp[id], id, repeticion, registro["antes"]["suficiente"], "->", registro["despues"]["suficiente"], flush=True)
    informe["resumen"] = {}
    for v in variantes:
        informe["resumen"][v] = {"ensayos": len(informe["pruebas"]),
            "coinciden": sum(r[v]["coincide"] for r in informe["pruebas"]),
            "errores_http": sum(r[v]["status"] != 200 for r in informe["pruebas"]),
            "afirmativas_indebidas": sum(not r["esperada"] and r[v]["suficiente"] is True for r in informe["pruebas"])}
    informe["regresiones"] = [{"id": r["id"], "repeticion": r["repeticion"]} for r in informe["pruebas"]
                              if r["antes"]["coincide"] and not r["despues"]["coincide"]]
    print(json.dumps({"resumen": informe["resumen"], "regresiones": informe["regresiones"]}), flush=True)
    return not informe["regresiones"] and informe["resumen"]["despues"]["afirmativas_indebidas"] == 0


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--modo", choices=["unitarios", "comparacion"], required=True)
    p.add_argument("--salida", type=Path, required=True)
    p.add_argument("--repeticiones", type=int, default=2)
    a = p.parse_args()
    if a.salida.exists() or not 1 <= a.repeticiones <= 3:
        p.error("Usa un archivo nuevo y entre una y tres repeticiones.")
    informe = {"plan": "PT-RAG-001", "modo": a.modo, "fecha_utc": datetime.now(timezone.utc).isoformat(),
               "corpus_sha256": sha(RAG / "fragmentos/corpus_dental.json"),
               "codigo_sha256": {str(p.relative_to(RAIZ)): sha(p) for p in
                   [RAG / "chat_terminal.py", RAG / "comparar_generacion.py", RAG / "verificar_respaldo.py", RAIZ / "Backend/chat.py"]},
               "pruebas": []}
    a.salida.parent.mkdir(parents=True, exist_ok=True)
    with a.salida.open("x", encoding="utf-8") as f: json.dump(informe, f, ensure_ascii=False)
    exito = unitarios(informe, a.salida) if a.modo == "unitarios" else comparacion(informe, a.salida, a.repeticiones)
    guardar(a.salida, informe)
    return 0 if exito else 1


if __name__ == "__main__":
    raise SystemExit(main())
