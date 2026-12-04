"""Comprobación antes/después con preguntas fijas; no mide exactitud clínica."""

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from chat_terminal import BuscadorDental, responder
from comparar_generacion import VERSION_INSTRUCCIONES
from verificar_respaldo import VERSION_VERIFICADOR


CARPETA = Path(__file__).resolve().parent
PREGUNTAS = [
    ("caries_sin_dolor", "Caries", "Si no me duele el diente, ¿igual puedo tener caries?"),
    ("sarro_cepillado", "Calculus", "Tengo algo duro pegado a los dientes, ¿el cepillado quita el sarro?"),
    ("encias_sangrado", "Gingivitis", "¿Por qué me sangran las encías cuando me cepillo?"),
    ("diente_ausente", "Hypodontia", "No me salió un diente definitivo, ¿qué significa agenesia?"),
    ("aftas_contagio", "Mouth Ulcer", "Me sale una llaga dentro de la boca, ¿las aftas se contagian?"),
    ("manchas_cepillado", "Tooth Discoloration", "¿Por qué se me manchan los dientes aunque me los cepille?"),
    ("caries_definicion", "Caries", "¿Qué es una caries?"),
]


def hashes_originales():
    rutas = sorted((CARPETA / "fuentes").glob("*.md")) + sorted((CARPETA / "originales_html").glob("*.html"))
    return {str(r.relative_to(CARPETA)): hashlib.sha256(r.read_bytes()).hexdigest() for r in rutas}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fase", choices=("antes", "despues", "ajuste_recuperacion", "revision_respaldo"), required=True)
    args = parser.parse_args()
    ruta = CARPETA / "resultados" / ("depuracion_indice_" + args.fase + ".json")
    if ruta.exists():
        raise SystemExit(f"El informe ya existe; se conserva: {ruta}")
    informe = {
        "fase": args.fase, "fecha_utc": datetime.now(timezone.utc).isoformat(),
        "version_instrucciones": VERSION_INSTRUCCIONES,
        "version_verificador": VERSION_VERIFICADOR,
        "alcance": "Prueba funcional de siete preguntas; no es evaluación representativa ni validación clínica.",
        "hashes_originales": hashes_originales(),
        "sha256_corpus": hashlib.sha256((CARPETA / "fragmentos/corpus_dental.json").read_bytes()).hexdigest(),
        "casos": [],
    }
    if args.fase != "antes":
        antes = json.loads((ruta.parent / "depuracion_indice_antes.json").read_text(encoding="utf-8"))
        if antes["hashes_originales"] != informe["hashes_originales"]:
            raise SystemExit("Cambió un documento original: no se puede comparar esta depuración.")
    buscador = BuscadorDental()
    informe["fragmentos_corpus"] = len(buscador.fragmentos)
    for identificador, categoria, pregunta in PREGUNTAS:
        buscador.categoria = categoria
        consulta = responder(pregunta, buscador)
        informe["casos"].append({"id": identificador, "categoria": categoria, **consulta})
        ruta.parent.mkdir(exist_ok=True)
        ruta.write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        resultado = consulta["resultado"]
        print(identificador, [f["id"] for f in consulta["fragmentos"]],
              "formato/citas:", not resultado["problemas_formato"],
              "segundos:", round(consulta["segundos_total"], 2), flush=True)
    print(f"Informe guardado: {ruta}", flush=True)


if __name__ == "__main__":
    main()
