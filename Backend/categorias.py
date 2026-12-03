"""Etiquetas canónicas compartidas por el contrato de la API y el RAG."""

CATEGORIAS = (
    "Calculus", "Caries", "Gingivitis", "Hypodontia", "Tooth Discoloration", "Mouth Ulcer",
)


def normalizar_categoria(etiqueta):
    if not isinstance(etiqueta, str):
        raise ValueError("La etiqueta de categoría debe ser texto.")
    alias = {c.lower(): c for c in CATEGORIAS}
    alias.update({"ulcers": "Mouth Ulcer", "mouth ulcers": "Mouth Ulcer"})
    clave = etiqueta.strip().replace("_", " ").lower()
    if clave not in alias:
        raise ValueError(f"Categoría desconocida: {etiqueta}")
    return alias[clave]


def clases_checkpoint(checkpoint):
    mapping = checkpoint.get("class_to_idx")
    nombres = checkpoint.get("class_names")
    por_nombre = None
    if nombres is not None:
        if not isinstance(nombres, (list, tuple)) or len(nombres) != 6:
            raise ValueError("class_names debe contener seis etiquetas ordenadas.")
        por_nombre = {i: normalizar_categoria(n) for i, n in enumerate(nombres)}
        if set(por_nombre.values()) != set(CATEGORIAS):
            raise ValueError("class_names no corresponde a las seis categorías dentales.")
    if mapping is None and por_nombre is not None:
        return por_nombre
    if mapping is None:
        return dict(enumerate(CATEGORIAS))
    if not isinstance(mapping, dict) or any(type(i) is not int for i in mapping.values()):
        raise ValueError("class_to_idx debe asociar etiquetas con índices enteros.")
    clases = {indice: normalizar_categoria(nombre) for nombre, indice in mapping.items()}
    if set(clases) != set(range(6)) or set(clases.values()) != set(CATEGORIAS):
        raise ValueError("class_to_idx no corresponde a las seis categorías dentales.")
    if por_nombre is not None and clases != por_nombre:
        raise ValueError("class_names y class_to_idx indican órdenes diferentes.")
    return clases
