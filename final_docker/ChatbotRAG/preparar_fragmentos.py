'''
1. Leer fuentes/caries_nidcr.md en UTF-8.
2. Separar los metadatos del cuerpo.
3. Dividir por secciones y crear fragmentos de hasta 120 tokens para ambos modelos.
4. Asociar cada fragmento con la referencia de la fuente.
5. Guardar el resultado en fragmentos/caries_nidcr.json.
'''

import json
import argparse
import re
import unicodedata
from pathlib import Path
import yaml
from transformers import AutoTokenizer


TOKENIZADORES = (
    ("intfloat/multilingual-e5-small", "passage: "),
    ("sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2", ""),
)
# Margen frente a los 128 tokens de MiniLM; incluye prefijos y tokens especiales.
LIMITE_TOKENS = 120
SECCIONES_BIBLIOGRAFICAS = {
    "bibliografia", "referencias", "referencias bibliograficas",
    "bibliografia y referencias", "references", "bibliography",
}


def es_bibliografia(titulo):
    limpio = "".join(c for c in unicodedata.normalize("NFD", titulo.lower())
                     if not unicodedata.combining(c))
    return limpio.strip(" #.:\t\r\n") in SECCIONES_BIBLIOGRAFICAS


def bloques_de_publicacion(metadatos):
    """Identificar las tarjetas de descarga por su contenedor HTML original."""
    origen = metadatos.get("origen_html")
    if not origen:
        return set()
    carpeta = Path(__file__).resolve().parent
    ruta = (carpeta / origen).resolve()
    if not ruta.is_relative_to(carpeta):
        raise ValueError("El HTML de origen debe estar dentro de ChatbotRAG.")
    from extraer_originales import Parser, bloques, clases, normalizar
    parser = Parser()
    parser.feed(ruta.read_text(encoding="utf-8"))
    return {normalizar(texto)
            for nodo in parser.raiz.nodos()
            if clases(nodo) & {"media--type-publication", "c-publication__content"}
            for _, texto in bloques(nodo)}


def depurar_para_indice(seccion, texto, bloques_publicacion=(), exclusiones=None):
    """Seleccionar texto indexable sin modificar el documento fuente."""
    registro = exclusiones if exclusiones is not None else []
    if es_bibliografia(seccion):
        registro.append({"motivo": "seccion_bibliografica", "texto": texto})
        return ""
    conservar = []
    bibliografia = False
    for parrafo in re.split(r"\n\s*\n", texto.strip()):
        normalizado = re.sub(r"\s+", " ", parrafo).strip()
        if es_bibliografia(normalizado):
            bibliografia = True
        if bibliografia:
            registro.append({"motivo": "bibliografia_en_seccion", "texto": parrafo})
        elif normalizado in bloques_publicacion or re.match(
                r"^(?:Download PDF\b|Descargar PDF\b)", normalizado, re.IGNORECASE):
            registro.append({"motivo": "bloque_descarga", "texto": parrafo})
        elif normalizado:
            conservar.append(parrafo)
    return "\n\n".join(conservar)


def leer_documento() -> str:
    # Partimos de la ubicación del script, sin depender de la terminal.
    carpeta_script = Path(__file__).resolve().parent
    ruta_fuente = carpeta_script / "fuentes" / "caries_nidcr.md"
    return ruta_fuente.read_text(encoding="utf-8")

def separar_documento(contenido: str) -> tuple[dict, str]:
    partes = contenido.split("---", maxsplit=2)

    if len(partes) != 3 or partes[0].strip():
        raise ValueError("El documento debe comenzar con metadatos entre ---.")

    metadatos = yaml.safe_load(partes[1])

    if not isinstance(metadatos, dict):
        raise ValueError("Los metadatos deben contener campos y valores.")

    cuerpo = partes[2].strip()

    if not cuerpo:
        raise ValueError("El documento no tiene contenido.")

    return metadatos, cuerpo

def dividir_texto(texto: str, tokenizadores: list) -> list[str]:
    # Conservamos el texto visible de los enlaces; la URL de la fuente va
    # en los metadatos. No necesitamos representar direcciones web como contenido.
    texto = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", texto)

    def cabe(candidato: str) -> bool:
        return all(
            len(tokenizador.encode(prefijo + candidato, truncation=False)) <= LIMITE_TOKENS
            for tokenizador, prefijo in tokenizadores
        )

    # Preferimos conservar párrafos, y solo dividirlos por oraciones si no caben.
    unidades = []
    for parrafo in re.split(r"\n\s*\n", texto.strip()):
        if cabe(parrafo):
            unidades.append(parrafo)
            continue
        for oracion in re.split(r"(?<=[.!?])\s+", parrafo):
            if cabe(oracion):
                unidades.append(oracion)
                continue
            # Respaldo para listas u oraciones muy largas: dividir por palabras.
            actual = ""
            for palabra in oracion.split():
                candidato = f"{actual} {palabra}".strip()
                if not cabe(candidato):
                    if not actual or not cabe(palabra):
                        raise ValueError("Una palabra supera el límite de tokens.")
                    unidades.append(actual)
                    actual = palabra
                else:
                    actual = candidato
            if actual:
                unidades.append(actual)

    partes = []
    actual = ""
    for unidad in unidades:
        candidato = f"{actual}\n\n{unidad}" if actual else unidad
        if actual and not cabe(candidato):
            partes.append(actual)
            actual = unidad
        else:
            actual = candidato
    if actual:
        partes.append(actual)
    return partes


def cargar_tokenizadores():
    return [
        (AutoTokenizer.from_pretrained(nombre), prefijo)
        for nombre, prefijo in TOKENIZADORES
    ]


def crear_fragmentos(metadatos: dict, cuerpo: str, tokenizadores=None, exclusiones=None) -> list[dict]:
    if tokenizadores is None:
        tokenizadores = cargar_tokenizadores()
    fragmentos = []
    publicaciones = bloques_de_publicacion(metadatos)

    for numero_seccion, bloque in enumerate(cuerpo.split("\n## ")[1:], start=1):
        seccion, texto = bloque.split("\n", maxsplit=1)
        descartados = []
        texto = depurar_para_indice(seccion, texto, publicaciones, descartados)
        if exclusiones is not None:
            exclusiones.extend({"fuente_id": metadatos["id"], "seccion": seccion.strip(), **d}
                               for d in descartados)
        if not texto.strip():
            continue

        for numero_parte, parte in enumerate(dividir_texto(texto, tokenizadores), start=1):
            fragmentos.append({
                "id": f"{metadatos['id']}_{numero_seccion:02d}_{numero_parte:02d}",
                "fuente_id": metadatos["id"],
                "titulo": metadatos["titulo"],
                "seccion": seccion.strip(),
                "institucion": metadatos["institucion"],
                "url": metadatos["url"],
                "categoria_modelo": metadatos["categoria_modelo"],
                "categorias_modelo": metadatos.get("categorias_modelo", [metadatos["categoria_modelo"]]),
                **{campo: metadatos[campo] for campo in (
                    "tipo_contenido", "nivel", "alcance", "localizador", "fecha_publicacion",
                    "ultima_revision_fuente", "grupo_contraste", "origen_html", "sha256_html",
                    "licencia", "url_licencia", "verificacion_literal",
                    "url_texto_original", "ficha_licencia_html", "sha256_ficha_licencia", "sustituye_a", "representacion",
                ) if campo in metadatos},
                "texto": parte,
            })

    return fragmentos


def guardar_fragmentos(fragmentos: list[dict], nombre="caries_nidcr.json") -> Path:
    carpeta_script = Path(__file__).resolve().parent
    carpeta_salida = carpeta_script / "fragmentos"
    carpeta_salida.mkdir(parents=True, exist_ok=True)

    ruta_salida = carpeta_salida / nombre
    ruta_salida.write_text(
        json.dumps(fragmentos, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return ruta_salida


def main() -> None:
    parser = argparse.ArgumentParser(description="Preparar fragmentos de caries o de todas las fuentes verificadas.")
    parser.add_argument("--todas", action="store_true", help="Generar archivos por fuente y corpus_dental.json.")
    argumentos = parser.parse_args()
    if argumentos.todas:
        preparar_corpus()
        return
    contenido = leer_documento()
    metadatos, cuerpo = separar_documento(contenido)

    fragmentos = crear_fragmentos(metadatos, cuerpo)

    print(f"Total de fragmentos: {len(fragmentos)}")

    for fragmento in fragmentos:
        print(f"\nID: {fragmento['id']}")
        print(f"Sección: {fragmento['seccion']}")
        print(f"Caracteres: {len(fragmento['texto'])}")
        print(f"Fuente: {fragmento['url']}")

    ruta_salida = guardar_fragmentos(fragmentos)
    print(f"\nFragmentos guardados en: {ruta_salida}")


def preparar_corpus():
    carpeta = Path(__file__).resolve().parent
    tokenizadores = cargar_tokenizadores()
    documentos = []
    exclusiones = []
    identificadores = set()
    for ruta in sorted((carpeta / "fuentes").glob("*.md")):
        metadatos, cuerpo = separar_documento(ruta.read_text(encoding="utf-8"))
        for campo in ("id", "titulo", "institucion", "url", "categoria_modelo", "tipo_contenido"):
            if not metadatos.get(campo):
                raise ValueError(f"Falta {campo} en {ruta.name}.")
        if metadatos["id"] in identificadores:
            raise ValueError(f"ID de fuente duplicado: {metadatos['id']}")
        identificadores.add(metadatos["id"])
        if metadatos.get("reemplazada_por") or metadatos.get("tipo_contenido") != "texto de la fuente":
            documentos.append((ruta, metadatos, []))
            continue
        fragmentos = crear_fragmentos(metadatos, cuerpo, tokenizadores, exclusiones)
        if not fragmentos:
            raise ValueError(f"La fuente {ruta.name} no tiene secciones ## con contenido.")
        documentos.append((ruta, metadatos, fragmentos))

    corpus = []
    catalogo = []
    for ruta, metadatos, fragmentos in documentos:
        if not fragmentos:
            catalogo.append({**metadatos, "archivo": "fuentes/" + ruta.name,
                             "estado": "sustituida" if metadatos.get("reemplazada_por") else "excluida_sintesis", "fragmentos": 0,
                             "motivo": "Se conserva como copia anterior; se utiliza la edición editorial indicada." if metadatos.get("reemplazada_por")
                             else "Pendiente de texto original y condiciones de reproducción; no se utiliza en el chat."})
            continue
        guardar_fragmentos(fragmentos, ruta.stem + ".json")
        corpus.extend(fragmentos)
        catalogo.append({**metadatos, "archivo": "fuentes/" + ruta.name,
                         "estado": "indexada", "fragmentos": len(fragmentos)})
    pendientes = carpeta / "fuentes_pendientes.json"
    if pendientes.exists():
        catalogo.extend(json.loads(pendientes.read_text(encoding="utf-8")))
    ruta_revision = carpeta / "revision_fuentes_pendientes.json"
    if ruta_revision.exists():
        revisiones = {e["id"]: e for e in json.loads(ruta_revision.read_text(encoding="utf-8"))["fuentes"]}
        for entrada in catalogo:
            if entrada.get("id") in revisiones:
                entrada["revision_pendiente"] = revisiones[entrada["id"]]
    ruta_corpus = guardar_fragmentos(corpus, "corpus_dental.json")
    (carpeta / "catalogo_fuentes.json").write_text(
        json.dumps(catalogo, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    ruta_exclusiones = carpeta / "resultados/exclusiones_indice.json"
    ruta_exclusiones.parent.mkdir(exist_ok=True)
    ruta_exclusiones.write_text(json.dumps({
        "criterio": "Excluir bibliografía y tarjetas de descarga solo del índice; fuentes originales intactas.",
        "exclusiones": exclusiones,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Fuentes indexadas: {sum(bool(f) for _, _, f in documentos)} | Fragmentos: {len(corpus)}")
    print(f"Bloques excluidos del índice: {len(exclusiones)}")
    print(f"Corpus generado en: {ruta_corpus}")

if __name__ == "__main__":
    main()
