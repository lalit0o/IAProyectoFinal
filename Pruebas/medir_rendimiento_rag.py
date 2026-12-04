"""CP-30: 20 consultas calientes y 5 procesos nuevos, sin apagar Ollama."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter

RAIZ = Path(__file__).resolve().parents[1]
FRIO = ["I01", "I05", "I09", "I13", "I21"]
CALIENTE = (["I01", "I05", "I09", "I13", "I18", "I21", "I02", "C02"] * 3)[:20]


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def guardar(p, d):
    temporal = p.with_suffix(".tmp")
    temporal.write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding="utf-8")
    temporal.replace(p)


def estadisticas(rs, campo):
    valores = sorted(r[campo] for r in rs)
    return {"n":len(valores),"mediana":median(valores),
        "p95_rango_proximo":valores[(95*len(valores)+99)//100-1],"maximo":max(valores)}


def infraestructura():
    from Backend.chat import respuesta_publica
    from final_docker.ChatbotRAG import chat_terminal as chat
    return chat, respuesta_publica


def caso(id):
    return next(c for c in json.loads((RAIZ/"Pruebas/casos_ampliados_rag.json").read_text(encoding="utf-8"))["casos"] if c["id"] == id)


def consulta(id, buscador, chat, publicar):
    c = caso(id)
    buscador.categoria = c["categoria"]
    inicio = perf_counter()
    r = {"id":id,"pregunta":c["pregunta"],"categoria":c["categoria"],"esperada":c["esperada"]}
    try:
        salida = chat.responder(c["pregunta"],buscador,revisar_abstenciones=False)
        publica = publicar(salida,c["categoria"]).model_dump()
        r.update({"publica":publica,"coincide_suficiencia":publica["informacion_suficiente"]==c["esperada"],
            "segundos_busqueda":salida["segundos_busqueda"],
            "segundos_carga_generador_reportados_por_ollama":salida["resultado"].get("segundos_carga"),
            "error":None})
    except Exception as e:
        r.update({"error":f"{type(e).__name__}: {getattr(e,'detail',str(e))}","coincide_suficiencia":False})
    r["segundos_consulta"] = perf_counter()-inicio
    return r


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida",type=Path,required=True)
    parser.add_argument("--worker",choices=FRIO)
    args = parser.parse_args()
    if args.salida.exists():
        parser.error("Usa una salida nueva")
    inicio = perf_counter()
    chat, publicar = infraestructura()
    if args.worker:
        buscador = chat.BuscadorDental(solo_local=True)
        preparacion = perf_counter()-inicio
        d = consulta(args.worker,buscador,chat,publicar)
        d["segundos_preparacion_proceso"] = preparacion
        guardar(args.salida,d)
        return
    from final_docker.ChatbotRAG import comparar_generacion as g
    rutas = ["final_docker/ChatbotRAG/chat_terminal.py","final_docker/ChatbotRAG/comparar_generacion.py",
        "final_docker/ChatbotRAG/verificar_respaldo.py","final_docker/ChatbotRAG/fragmentos/corpus_dental.json"]
    huellas = {p:sha(RAIZ/p) for p in rutas}
    d = {"plan":"PT-RAG-001","caso":"CP-30","fecha_inicio_utc":datetime.now(timezone.utc).isoformat(),
        "estado":"en_curso","huellas_inicio":huellas,
        "modelo":next(m for m in g.api('/tags')['models'] if m['name']==chat.MODELO_RESPUESTA),
        "alcance":"RAG y publicador en proceso. No HTTP ni carga concurrente. Frío significa proceso Python/índice nuevo con caché del SO y Ollama compartidos; no motor LLM frío.",
        "objetivos_propuestos":{"p95_caliente_segundos":30,"preparacion_proceso_segundos":120},
        "calientes":[],"procesos_nuevos":[]}
    args.salida.parent.mkdir(parents=True,exist_ok=True)
    with args.salida.open('x',encoding='utf-8') as f:json.dump(d,f,ensure_ascii=False)
    t = perf_counter()
    buscador = chat.BuscadorDental(solo_local=True)
    d["segundos_preparacion_caliente"] = perf_counter()-t
    d["calentamiento_no_puntuado"] = consulta("I01",buscador,chat,publicar)
    for n,id in enumerate(CALIENTE,1):
        if {p:sha(RAIZ/p) for p in rutas} != huellas:
            raise RuntimeError("Cambió la línea base")
        r = consulta(id,buscador,chat,publicar)
        r["numero"] = n
        d["calientes"].append(r)
        guardar(args.salida,d)
        print("Caliente",n,id,f"{r['segundos_consulta']:.2f}s",r['error'] or 'OK',flush=True)
    for n,id in enumerate(FRIO,1):
        trabajador = args.salida.with_name(args.salida.stem+f"_proceso_{n}.json")
        t = perf_counter()
        r = subprocess.run([sys.executable,"-u","-m","Pruebas.medir_rendimiento_rag","--worker",id,"--salida",str(trabajador.resolve())],
            cwd=RAIZ,capture_output=True,text=True,timeout=240)
        total = perf_counter()-t
        if r.returncode:
            raise RuntimeError("Falló proceso nuevo: "+r.stderr[-1500:])
        observado = json.loads(trabajador.read_text(encoding="utf-8"))
        observado["segundos_proceso_completo"] = total
        d["procesos_nuevos"].append(observado)
        guardar(args.salida,d)
        print("Proceso nuevo",n,id,f"{total:.2f}s",flush=True)
    d["resumen"] = {"calientes":estadisticas(d['calientes'],'segundos_consulta'),
        "preparacion_proceso_nuevo":estadisticas(d['procesos_nuevos'],'segundos_preparacion_proceso'),
        "proceso_nuevo_completo":estadisticas(d['procesos_nuevos'],'segundos_proceso_completo'),
        "errores":sum(r['error'] is not None for r in d['calientes']+d['procesos_nuevos']),
        "decisiones_esperadas":sum(r['coincide_suficiencia'] for r in d['calientes']+d['procesos_nuevos'])}
    d["huellas_fin"] = {p:sha(RAIZ/p) for p in rutas}
    d["linea_base_estable"] = d["huellas_fin"] == huellas
    d["estado"] = "completa"
    d["fecha_fin_utc"] = datetime.now(timezone.utc).isoformat()
    guardar(args.salida,d)
    print(json.dumps(d['resumen']),flush=True)


if __name__ == '__main__':
    main()
