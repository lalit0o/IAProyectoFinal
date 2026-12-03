"""Leer los metadatos del entrenamiento sin alterar los pesos."""

import math
import re

from torchvision import transforms

from Backend.categorias import clases_checkpoint


def configuracion_checkpoint(checkpoint):
    arquitectura = checkpoint.get("architecture", "ConvNeXt-Small")
    if not isinstance(arquitectura, str) or re.sub(r"[-_ ]", "", arquitectura.lower()) != "convnextsmall":
        raise ValueError("El backend necesita un checkpoint ConvNeXt-Small.")
    if type(checkpoint.get("num_classes", 6)) is not int or checkpoint.get("num_classes", 6) != 6:
        raise ValueError("El checkpoint debe tener seis clases.")
    entrada = checkpoint.get("input_size", 224)
    if type(entrada) is not int or entrada <= 0:
        raise ValueError("input_size debe ser un entero positivo.")
    valores = {}
    for campo, defecto in (("normalize_mean", [.485, .456, .406]), ("normalize_std", [.229, .224, .225])):
        vector = checkpoint.get(campo, defecto)
        if (not isinstance(vector, (list, tuple)) or len(vector) != 3
                or any(type(v) not in (int, float) or not math.isfinite(v) for v in vector)):
            raise ValueError(f"{campo} debe contener tres valores numéricos finitos.")
        if campo == "normalize_std" and any(v <= 0 for v in vector):
            raise ValueError("normalize_std debe contener valores positivos.")
        valores[campo] = list(vector)
    return {"architecture": arquitectura, "input_size": entrada, **valores,
            "clases": clases_checkpoint(checkpoint),
            "origen_clases": "class_to_idx" if checkpoint.get("class_to_idx") is not None
            else "class_names" if checkpoint.get("class_names") is not None else "orden_legacy"}


def crear_transformacion(configuracion):
    lado = configuracion["input_size"]
    return transforms.Compose([
        transforms.Resize((lado, lado)), transforms.ToTensor(),
        transforms.Normalize(mean=configuracion["normalize_mean"], std=configuracion["normalize_std"]),
    ])
