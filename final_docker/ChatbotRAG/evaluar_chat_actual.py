"""Preguntas humanas ya recopiladas, con búsqueda real y sin contexto fijado a mano."""

import hashlib
import argparse
import json
from pathlib import Path

from chat_terminal import VERSION_BUSQUEDA, BuscadorDental, responder
from comparar_generacion import VERSION_INSTRUCCIONES
from verificar_respaldo import VERSION_VERIFICADOR


def main():
    carpeta = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, help="Ruta relativa a ChatbotRAG; nunca sobrescribe un informe.")
    parser.add_argument("--ids", nargs="+", help="Repetir únicamente los casos indicados.")
    args = parser.parse_args()
    salida = carpeta / (args.salida or Path(f"resultados/validacion_chat_v{VERSION_INSTRUCCIONES}_revisado_v{VERSION_VERIFICADOR}_busqueda_v{VERSION_BUSQUEDA}.json"))
    if salida.exists():
        raise SystemExit(f"Se conserva el informe existente: {salida}")
    preguntas = json.loads((carpeta / "casos_preguntas_publicadas.json").read_text(encoding="utf-8"))
    if args.ids:
        disponibles = {p["id"] for p in preguntas}
        if set(args.ids) - disponibles:
            parser.error("Se indicó un ID de caso inexistente.")
        preguntas = [p for p in preguntas if p["id"] in args.ids]
    informe = {"version_instrucciones": VERSION_INSTRUCCIONES,
               "version_busqueda": VERSION_BUSQUEDA,
               "version_verificador": VERSION_VERIFICADOR,
               "sha256_corpus": hashlib.sha256((carpeta / "fragmentos/corpus_dental.json").read_bytes()).hexdigest(),
               "alcance": "Muestra pequeña previamente utilizada; no es un conjunto independiente ni validación clínica.",
               "casos": []}
    buscador = BuscadorDental()
    salida.parent.mkdir(parents=True, exist_ok=True)
    for pregunta in preguntas:
        buscador.categoria = pregunta["categoria_modelo"]
        # No enviar ni la suficiencia esperada ni los IDs fijados en la prueba antigua.
        consulta = responder(pregunta["pregunta"], buscador)
        informe["casos"].append({"caso": pregunta, "consulta": consulta})
        salida.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        validada = consulta["resultado"]["respuesta_validada"]
        print(pregunta["id"], "esperada:", pregunta["informacion_suficiente_esperada"],
              "obtenida:", validada["informacion_suficiente"] if validada else "rechazada", flush=True)


if __name__ == "__main__":
    main()
