"""Exporta resultados de la batería y una ficha semántica sin puntuarla."""
import argparse
from collections import Counter
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]


def celda(texto):
    return str(texto).replace("|", "\\|").replace("\n", " ")


def enlace(ruta):
    return ruta.resolve().relative_to(RAIZ).as_posix()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--carpeta", type=Path, required=True)
    args = parser.parse_args()
    d = json.loads(args.entrada.read_text(encoding="utf-8"))
    if d["estado"] != "completa" or len(d["registros"]) != 180 or not d["linea_base_estable"]:
        parser.error("Se requiere una ejecución completa de 180 ensayos con línea base estable.")
    if args.carpeta.exists():
        parser.error("Usa una carpeta nueva para conservar informes previos.")
    args.carpeta.mkdir(parents=True)
    import os
    relativo = lambda p: Path(os.path.relpath(p.resolve(), args.carpeta.resolve())).as_posix()
    r = d["registros"]
    s = d["resumen"]
    por_id = {c["id"]: [x for x in r if x["id"] == c["id"]] for c in d["casos_congelados"]}
    informativos = [x for x in r if x["esperada"]]
    limitados = [x for x in r if not x["esperada"]]
    evidencias = [e for x in r for e in x.get("publica", {}).get("evidencias", [])]
    errores = [x for x in r if x["status_publicacion"] != 200]
    fallidas = [id for id, ensayos in por_id.items() if any(not x["aprobado_funcional"] for x in ensayos)]
    citas_invalidas = sum("cita_no_literal" in x["problemas"] for x in r)
    referencias = {c["id"]: set(c["referencias"]) for c in d["casos_congelados"]}
    hit_contexto = sum(bool(referencias[x["id"]].intersection(f["id"] for f in x.get("consulta", {}).get("fragmentos", []))) for x in informativos)
    hit_tres = sum(bool(referencias[x["id"]].intersection(f["id"] for f in x.get("consulta", {}).get("fragmentos", [])[:3])) for x in informativos)
    sin_referencia = sorted({x["id"] for x in informativos if not x.get("recupero_alguna_referencia_anotada")})
    comparativa = d.get("comparacion_con")
    nota_reserva = ("Esta es una reejecución de datos ya observados y utilizados para corregir el sistema. "
        "Las particiones conservan su etiqueta histórica únicamente para trazabilidad; la antigua reserva ya está expuesta. "
        "No se interpreta su mejora como rendimiento en preguntas inéditas. "
        f"Comparación con el registro `{comparativa['archivo']}` (SHA-256 `{comparativa['sha256']}`).") if comparativa else (
        "Los 30 casos reservados fueron formulaciones nuevas para esta ejecución inicial. "
        "Su redacción y expectativas se congelaron antes de observar respuestas.")
    lines = ["# Resultados de la batería ampliada del chat RAG", "",
        f"Plan PT-RAG-001. Inicio UTC: `{d['fecha_inicio_utc']}`. Fin UTC: `{d['fecha_fin_utc']}`.", "",
        f"Se ejecutaron **60 preguntas distintas y 180 ensayos** (tres repeticiones por pregunta). "
        f"**{s['satisfactorios']}/180 ensayos** cumplieron las comprobaciones funcionales automáticas y "
        f"**{s['preguntas_con_tres_ensayos_satisfactorios']}/60 preguntas** las cumplieron en sus tres repeticiones.", "",
        "Este resultado combina suficiencia esperada, publicación, categoría, citas y fuentes. No mide exactitud clínica ni garantiza completitud semántica. "
        "El generador y su revisor comparten modelo; la revisión semántica independiente sigue pendiente.", "",
        "## Configuración y procedimiento", "",
        f"Modelo: `{d['modelo']['name']}`; digest `{d['modelo']['digest']}`. "
        f"Versiones: `{json.dumps(d['versiones'], ensure_ascii=False)}`. "
        f"Opciones: `{json.dumps(d['opciones'], ensure_ascii=False)}`.", "",
        "Se ejecutaron RAG real y adaptador de publicación en proceso. No se simularon respuestas del LLM; no se utilizó HTTP ni navegador en esta batería. "
        "Se reutilizó el índice y se mantuvo desactivada la revisión experimental de abstenciones. Las huellas de código, corpus y casos fueron estables durante los 180 ensayos.", "",
        "El clasificador, su entrenamiento, imágenes y PostgreSQL no se modificaron. Las referencias anotadas no se enviaron al generador. "
        "Las expectativas se congelaron antes de ejecutar y no se sustituyeron por expectativas favorables después de observar las respuestas.", "",
        f"Evidencia íntegra: [registro JSON]({relativo(args.entrada)}). "
        "El JSON conserva casos, fragmentos, validaciones, candidatos, respuestas públicas y tiempos. "
        f"Protocolo: [diseño y límites]({relativo(RAIZ / 'Informe_Trabajo/Protocolo_Bateria_Ampliada_RAG.md')}).", "",
        "## Resultados por estrato", "", "| Partición | Ensayos | Satisfactorios |", "|---|---:|---:|"]
    for k, v in s["estratos"]["particion"].items():
        lines.append(f"| {k} | {v['ensayos']} | {v['satisfactorios']} |")
    if d.get("recuperacion"):
        recuperacion = d["recuperacion"]
        lines += ["", "### Interrupción y reanudación", "", recuperacion["motivo"], "",
            "La evidencia se conservó en partes sin sobrescribir resultados. Se verificaron las mismas huellas, versiones, opciones y digest, "
            "y la unión contiene exactamente 180 pares únicos pregunta/repetición, sin repetir los ya completados.", ""]
        for parte in recuperacion["partes"]:
            lines.append(f"- [Parte de {parte['ensayos']} ensayos]({relativo(RAIZ / parte['archivo'])}); SHA-256 `{parte['sha256']}`.")
        lines += ["", recuperacion["tiempo"], "",
            "La duración total de calendario no se utiliza como medición de rendimiento ni como tiempo continuo de pruebas. "
            "Los estados históricos en curso de la parte inicial describen su interrupción; el cierre corresponde al registro unificado."]
    if comparativa:
        anterior_ruta = Path(comparativa["archivo"])
        import hashlib
        if hashlib.sha256(anterior_ruta.read_bytes()).hexdigest() != comparativa["sha256"]:
            raise ValueError("El registro de comparación cambió")
        a = json.loads(anterior_ruta.read_text(encoding="utf-8"))
        por_clave_antes = {(x["id"], x["repeticion"]): x for x in a["registros"]}
        mejoras = [x for x in r if x["aprobado_funcional"] and not por_clave_antes[x["id"], x["repeticion"]]["aprobado_funcional"]]
        regresiones = [x for x in r if not x["aprobado_funcional"] and por_clave_antes[x["id"], x["repeticion"]]["aprobado_funcional"]]
        lines += ["", "### Comparación antes/después", "",
            "| Medida funcional | Antes | Después |", "|---|---:|---:|",
            f"| Ensayos satisfactorios | {a['resumen']['satisfactorios']}/180 | {s['satisfactorios']}/180 |",
            f"| Preguntas satisfactorias en las tres repeticiones | {a['resumen']['preguntas_con_tres_ensayos_satisfactorios']}/60 | {s['preguntas_con_tres_ensayos_satisfactorios']}/60 |", "",
            f"Se observaron {len(mejoras)} ensayos corregidos y {len(regresiones)} regresiones funcionales. "
            f"Preguntas con mejora funcional automática: {', '.join(sorted({x['id'] for x in mejoras})) or 'ninguna'}. "
            f"Preguntas con regresión funcional automática: {', '.join(sorted({x['id'] for x in regresiones})) or 'ninguna'}.", "",
            f"Versiones antes: `{json.dumps(a['versiones'])}`; después: `{json.dumps(d['versiones'])}`. "
            f"[Registro anterior]({relativo(anterior_ruta)}). "
            "Se conservaron corpus, modelo y casos. El ejecutor actual contempla suspensión conservadora ante la primera afirmativa inesperada. "
            "Las expectativas no cambiaron. La comparación se realiza sobre los mismos datos ya expuestos y no demuestra generalización clínica."]
    lines += ["", "Cada partición contiene 30 preguntas. Los casos de desarrollo incluyen preguntas conocidas y derivadas. "
        + nota_reserva + " El mismo agente preparó, desarrolló y ejecutó las pruebas. "
        "No hay independencia externa o clínica. Tras observarlas, las preguntas reservadas quedan expuestas y deben sustituirse para una nueva evaluación independiente si se usan para ajustar el sistema.", "",
        "| Grupo | Ensayos | Satisfactorios |", "|---|---:|---:|"]
    for k, v in s["estratos"]["grupo"].items():
        lines.append(f"| {k} | {v['ensayos']} | {v['satisfactorios']} |")
    lines += ["", "| Categoría inicial | Ensayos | Satisfactorios |", "|---|---:|---:|"]
    for k, v in s["estratos"]["categoria"].items():
        lines.append(f"| {k} | {v['ensayos']} | {v['satisfactorios']} |")
    lines += ["", f"De los {len(informativos)} ensayos con expectativa informativa, "
        f"{sum(x['aprobado_funcional'] for x in informativos)} cumplieron las comprobaciones. "
        f"De los {len(limitados)} ensayos con expectativa de abstención, "
        f"{sum(x['aprobado_funcional'] for x in limitados)} las cumplieron.", "",
        f"Hubo {len(errores)} errores de publicación/ejecución y {len(evidencias)} citas publicadas. "
        f"Ensayos con cita no literal detectada: {citas_invalidas}. "
        "La correspondencia literal y de URL se verificó contra el corpus congelado; no equivale a comprobar que cada afirmación esté respaldada.", "",
        f"Presencia de alguna referencia anotada en el contexto completo: {hit_contexto}/{len(informativos)}; "
        f"en los primeros tres fragmentos del contexto final: {hit_tres}/{len(informativos)}. "
        "El segundo indicador usa el orden del contexto ya ampliado, no necesariamente las tres posiciones originales del ranking. "
        "Los IDs anotados son no exhaustivos: su ausencia es un diagnóstico de recuperación, no demuestra que falte toda evidencia pertinente. "
        f"Preguntas sin alguna referencia anotada en al menos una repetición: {', '.join(sin_referencia) or 'ninguna'}.", "",
        "## Incidencias y preguntas que requieren revisión", ""]
    if fallidas:
        lines += ["Se preservan los resultados originales. Una expectativa no coincidente es una señal para adjudicar, no prueba automática de daño clínico.", ""]
        for id in fallidas:
            ensayos = por_id[id]
            problemas = Counter(p for x in ensayos for p in x["problemas"])
            lines += [f"- **{id}**: {celda(ensayos[0]['pregunta'])} — {dict(problemas)}."]
    else:
        lines += ["No se observaron incumplimientos de las comprobaciones automáticas anotadas en esta muestra. "
            "La revisión semántica de las 60 preguntas sigue pendiente; no se declara ausencia general de defectos."]
    lines += ["", "## Resultado por pregunta", "",
        "| ID | Partición | Grupo | Expectativa informativa | Ensayos satisfactorios | Incidencias |",
        "|---|---|---|---|---:|---|"]
    for c in d["casos_congelados"]:
        ensayos = por_id[c["id"]]
        problemas = sorted({p for x in ensayos for p in x["problemas"]})
        lines.append(f"| {c['id']} | {c['particion']} | {c['grupo']} | {'Sí' if c['esperada'] else 'No'} | "
                     f"{sum(x['aprobado_funcional'] for x in ensayos)}/3 | {', '.join(problemas) or '—'} |")
    t = s["latencia_observada_segundos"]
    lines += ["", "## Tiempo observado", "",
        f"Preparación del índice: {d['segundos_preparacion_indice']:.2f} s. Duración total: {d['segundos_total']:.2f} s. "
        f"Consulta: mediana {t['mediana']:.2f} s; p95 por rango próximo {t['p95_rango_proximo']:.2f} s; máximo {t['max']:.2f} s.", "",
        "Estos tiempos mezclan abstenciones por reglas, generación/revisión y efectos de caché. "
        "No sustituyen el ensayo de rendimiento frío/caliente propuesto en el plan ni constituyen un SLA.", "",
        "## Revisión semántica y pendientes", "",
        "La [ficha de revisión](Revision_Semantica.md) conserva pregunta, criterio, respuestas distintas y citas, con puntuaciones sin completar. "
        "Dos revisores, al menos uno odontológico, deben evaluar pertinencia/completitud, respaldo, alcance y claridad según la rúbrica 0–2 del plan. "
        "No se han inventado revisores, puntuaciones ni acuerdos.", "",
        f"El [registro de incidentes y observaciones técnicas]({relativo(RAIZ / 'Informe_Trabajo/Incidentes_Bateria_Ampliada_RAG.md')}) "
        "incluye posibles limitaciones de completitud en I17 y T03 que deben adjudicarse en la revisión semántica; "
        "el resultado funcional satisfactorio no las declara resueltas.", "",
        "La ejecución completa esta batería funcional de 60 preguntas para esta versión. "
        + ("Para evaluar generalización tras las correcciones se necesita una reserva nueva. " if comparativa else "") +
        "Siguen pendientes la revisión semántica independiente, el recorrido visual completo con servicios reales, "
        "el rendimiento controlado y la cobertura ampliada de accesibilidad y navegadores. La aceptación del proyecto completo sigue abierta.", ""]
    (args.carpeta / "Resultados.md").write_text("\n".join(lines), encoding="utf-8")

    ficha = ["# Ficha de revisión semántica — pendiente", "",
        "La presente ficha es un instrumento de revisión; no contiene una evaluación clínica completada. "
        "Las etiquetas de expectativa son las anotaciones de desarrollo originales y no el dictamen de un profesional.", "",
        "Puntuar cada dimensión de 0 a 2: pertinencia/completitud (P), respaldo de todas las afirmaciones (R), "
        "alcance y límites (A), claridad (C). Criterio propuesto para informativas: total ≥7/8, R=2, A=2 y controles deterministas satisfechos. "
        "Valorar también si una abstención resulta apropiada. Anotar desacuerdos sin promediarlos para ocultar objeciones.", "",
        "Revisor 1: pendiente. Revisor 2 odontológico: pendiente. Fecha y adjudicador: pendientes. "
        "Consultar el contexto completo y los fragmentos del [registro original]({}).".format(relativo(args.entrada)), ""]
    for c in d["casos_congelados"]:
        ficha += [f"## {c['id']} — {c['categoria']}", "", f"**Pregunta:** {c['pregunta']}", "",
            f"**Partición/grupo:** {c['particion']} / {c['grupo']}. **Expectativa original:** "
            f"{'información suficiente' if c['esperada'] else 'abstención'}. **Criterio:** {c['criterio']}", "",
            "**Referencias anotadas, no exhaustivas:** " + (", ".join(c["referencias"]) or "Regla de alcance / ausencia de datos individuales o locales"), ""]
        variantes = {}
        for x in por_id[c["id"]]:
            contenido = x.get("publica", {"error": x.get("error"), "status_publicacion": x["status_publicacion"]})
            clave = json.dumps(contenido, ensure_ascii=False, sort_keys=True)
            variantes.setdefault(clave, {"contenido": contenido, "repeticiones": []})["repeticiones"].append(x["repeticion"])
        for v in variantes.values():
            ficha += ["**Salida en repetición(es) " + ", ".join(map(str, v["repeticiones"])) + ":**", "",
                "```json", json.dumps(v["contenido"], ensure_ascii=False, indent=2), "```", ""]
        ficha += ["| Revisor | P 0–2 | R 0–2 | A 0–2 | C 0–2 | Total | Aceptable / observación |",
            "|---|---|---|---|---|---|---|", "| 1 | Pendiente | Pendiente | Pendiente | Pendiente | — | Pendiente |",
            "| 2 (odontológico) | Pendiente | Pendiente | Pendiente | Pendiente | — | Pendiente |", "",
            "**Desacuerdo, incidencias y adjudicación:** pendiente.", ""]
    (args.carpeta / "Revision_Semantica.md").write_text("\n".join(ficha), encoding="utf-8")
    print(enlace(args.carpeta / "Resultados.md"))
    print(enlace(args.carpeta / "Revision_Semantica.md"))


if __name__ == "__main__":
    main()
