"""Archiva los archivos registrados cuando aún coinciden con la línea base."""
import argparse
from datetime import datetime, timezone
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import platform
import sys

RAIZ = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, required=True)
    parser.add_argument("--carpeta", type=Path, required=True)
    args = parser.parse_args()
    d = json.loads(args.entrada.read_text(encoding="utf-8"))
    contenido = {}
    for relativa, esperada in d["huellas_inicio"].items():
        origen = (RAIZ / relativa).resolve()
        if not origen.is_relative_to(RAIZ) or Path(relativa).is_absolute():
            parser.error("Archivo fuera del proyecto")
        datos = origen.read_bytes()
        if hashlib.sha256(datos).hexdigest() != esperada:
            parser.error("La versión actual ya no coincide: " + relativa)
        contenido[relativa] = datos
    if args.carpeta.exists():
        parser.error("Usa una carpeta nueva")
    args.carpeta.mkdir(parents=True)
    for relativa, datos in contenido.items():
        destino = args.carpeta / relativa
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(datos)
    manifest = {"fecha_utc": datetime.now(timezone.utc).isoformat(),
                "registro_origen": str(args.entrada), "huellas": d["huellas_inicio"],
                "python": sys.version, "plataforma": platform.platform(),
                "dependencias": {p: version(p) for p in ("torch", "numpy", "sentence-transformers", "transformers", "scikit-learn", "fastapi", "pydantic")},
                "alcance": "Archivos registrados y versiones del entorno. No incluye modelos, pesos, entorno virtual ni todas las dependencias transitivas. Las copias son evidencia; no se ejecutan desde esta carpeta."}
    (args.carpeta / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Archivados", len(contenido), "archivos coincidentes.")


if __name__ == "__main__":
    main()
