"""Reempaquetar un checkpoint PyTorch extraído, sin entrenarlo ni cambiar sus tensores.

Desde la raíz: Backend/.venv/Scripts/python.exe -m Backend.reconstruir_modelo
"""

import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

import torch

from Backend.configuracion_modelo import configuracion_checkpoint


BASE = Path(__file__).resolve().parent


def hash_archivo(ruta):
    with ruta.open("rb") as archivo:
        return hashlib.file_digest(archivo, "sha256").hexdigest()


def reconstruir(origen, destino):
    origen, destino = Path(origen).resolve(), Path(destino).resolve()
    if destino.exists():
        raise FileExistsError(f"Se conserva el archivo existente: {destino}")
    for nombre in ("data.pkl", "version", "byteorder"):
        if not (origen / nombre).is_file():
            raise ValueError(f"Falta {nombre} en el checkpoint extraído.")
    archivos = sorted(p for p in origen.rglob("*") if p.is_file())
    if not any(p.parent.name == "data" for p in archivos):
        raise ValueError("No se encontraron los datos de los tensores.")
    if any(not p.resolve().is_relative_to(origen) for p in archivos):
        raise ValueError("La carpeta contiene archivos externos mediante enlaces.")
    hashes = {p.relative_to(origen).as_posix(): hash_archivo(p) for p in archivos}
    destino.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=destino.parent, suffix=".pth.tmp", delete=False) as archivo:
        temporal = Path(archivo.name)
    try:
        with zipfile.ZipFile(temporal, "w", compression=zipfile.ZIP_STORED, allowZip64=True) as zip_modelo:
            for ruta in archivos:
                zip_modelo.write(ruta, "oral_disease_model/" + ruta.relative_to(origen).as_posix())
        checkpoint = torch.load(temporal, map_location="cpu", weights_only=True)
        configuracion = configuracion_checkpoint(checkpoint)
        if not isinstance(checkpoint.get("model_state_dict"), dict) or not checkpoint["model_state_dict"]:
            raise ValueError("El checkpoint no contiene model_state_dict.")
        with zipfile.ZipFile(temporal) as zip_modelo:
            for nombre, esperado in hashes.items():
                with zip_modelo.open("oral_disease_model/" + nombre) as entrada:
                    if hashlib.file_digest(entrada, "sha256").hexdigest() != esperado:
                        raise ValueError(f"Contenido distinto al original: {nombre}")
        if any(hash_archivo(origen / nombre) != sha for nombre, sha in hashes.items()):
            raise ValueError("Cambió un archivo original durante la reconstrucción.")
        informe = {"origen": str(origen), "destino": str(destino),
                   "sha256_checkpoint": hash_archivo(temporal), "archivos_originales": hashes,
                   "originales_intactos": True, "configuracion": configuracion,
                   "tensores": len(checkpoint["model_state_dict"])}
        # rename no sobrescribe un destino existente en Windows.
        temporal.rename(destino)
        destino.with_suffix(".procedencia.json").write_text(json.dumps(informe, ensure_ascii=False, indent=2), encoding="utf-8")
        return informe
    finally:
        if temporal.exists():
            temporal.unlink()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--origen", type=Path, default=BASE.parent / "Modelo/oral_disease_model")
    parser.add_argument("--destino", type=Path, default=BASE / "oral_disease_model.pth")
    args = parser.parse_args()
    informe = reconstruir(args.origen, args.destino)
    print(json.dumps({k: v for k, v in informe.items() if k != "archivos_originales"}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
