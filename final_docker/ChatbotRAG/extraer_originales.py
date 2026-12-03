"""Extracción textual reproducible, sin resumen, traducción ni corrección editorial."""

import hashlib
import argparse
import json
import re
from html.parser import HTMLParser
from pathlib import Path

import yaml
from fuentes_aprobadas import NUEVAS_FUENTES


CARPETA = Path(__file__).resolve().parent
VACIOS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class Nodo:
    def __init__(self, tag, atributos=None):
        self.tag = tag
        self.atributos = dict(atributos or [])
        self.hijos = []

    def nodos(self):
        yield self
        for hijo in self.hijos:
            if isinstance(hijo, Nodo):
                yield from hijo.nodos()

    def texto(self):
        if self.tag in {"script", "style", "noscript"}:
            return ""
        return "".join(h if isinstance(h, str) else ("\n" if h.tag == "br" else h.texto()) for h in self.hijos)


class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.raiz = Nodo("documento")
        self.pila = [self.raiz]

    def handle_starttag(self, tag, attrs):
        if tag == "p" and any(n.tag == "p" for n in self.pila):
            while self.pila[-1].tag != "p":
                self.pila.pop()
            self.pila.pop()
        nodo = Nodo(tag, attrs)
        self.pila[-1].hijos.append(nodo)
        if tag not in VACIOS:
            self.pila.append(nodo)

    def handle_endtag(self, tag):
        for indice in range(len(self.pila) - 1, 0, -1):
            if self.pila[indice].tag == tag:
                del self.pila[indice:]
                break

    def handle_data(self, texto):
        self.pila[-1].hijos.append(texto)


def normalizar(texto):
    return re.sub(r"\s+", " ", texto).strip()


def clases(nodo):
    return set(nodo.atributos.get("class", "").split())


def bloques(nodo):
    if nodo.tag in {"script", "style", "noscript", "nav", "form"} or "toc" in clases(nodo):
        return []
    if nodo.tag == "a" and normalizar(nodo.texto()) == "Back to top":
        return []
    if nodo.tag in {"h1", "h2", "h3", "h4", "h5", "h6"}:
        texto = normalizar(nodo.texto())
        return [("h", texto)] if texto else []
    if nodo.tag == "table":
        filas = []
        for fila in nodo.nodos():
            if fila.tag == "tr":
                celdas = [normalizar(c.texto()) for c in fila.hijos if isinstance(c, Nodo) and c.tag in {"td", "th"}]
                if celdas:
                    filas.append(" | ".join(celdas))
        return [("p", "\n".join(filas))] if filas else []
    if nodo.tag in {"p", "li", "figcaption"}:
        significativos = [h for h in nodo.hijos if isinstance(h, Nodo) or str(h).strip()]
        if (nodo.tag == "p" and len(significativos) == 1
                and isinstance(significativos[0], Nodo) and significativos[0].tag in {"b", "strong"}
                and len(normalizar(nodo.texto())) < 180):
            return [("h", normalizar(nodo.texto()))]
        # Los párrafos con listas se recorren para no perder sus bloques.
        if not any(isinstance(h, Nodo) and h.tag in {"ul", "ol", "p", "table"} for h in nodo.hijos):
            texto = normalizar(nodo.texto())
            if texto and texto != "Back to top":
                return [("p", texto)]
    salida = []
    texto_pendiente = []

    def vaciar():
        texto = normalizar("".join(texto_pendiente))
        if texto and texto != "Back to top":
            salida.append(("p", texto))
        texto_pendiente.clear()

    for hijo in nodo.hijos:
        if isinstance(hijo, str):
            texto_pendiente.append(hijo)
        elif hijo.tag in {"a", "b", "strong", "i", "em", "span", "sup", "sub", "br"}:
            texto_pendiente.append("\n" if hijo.tag == "br" else hijo.texto())
        else:
            vaciar()
            salida.extend(bloques(hijo))
    vaciar()
    return salida


def renderizar(lista):
    partes = []
    if lista and lista[0][0] != "h":
        partes.append("## Texto original")
    for tipo, texto in lista:
        partes.append(("## " if tipo == "h" else "") + texto)
    return "\n\n".join(partes) + "\n"


def seleccionar_secciones(lista, permitidas):
    salida, activa = [], False
    for tipo, texto in lista:
        if tipo == "h":
            activa = texto in permitidas
        if activa:
            salida.append((tipo, texto))
    return salida


def bloques_editoriales(nodos):
    """Texto de las líneas PDF2HTML; unir solo los guiones de fin de línea."""
    lineas = [normalizar(n.texto()) for n in nodos if n.tag == "div" and "t" in clases(n)]
    encabezados = {"INTRODUCCIÓN", "MATERIAL Y MÉTODO", "RESULTADOS", "DISCUSIÓN", "CONCLUSIONES", "BIBLIOGRAFÍA"}
    salida, acumulado, activa = [], [], False

    def vaciar():
        if acumulado:
            texto = "\n".join(acumulado)
            texto = re.sub(r"-\n(?=[a-záéíóúüñ])", "", texto)
            salida.append(("p", normalizar(texto)))
            acumulado.clear()

    for linea in lineas:
        if linea in encabezados:
            vaciar()
            salida.append(("h", linea))
            activa = True
        elif activa and not re.search(r"ODONTOLOGÍA VITAL|Odontología Vital Enero-Junio", linea):
            acumulado.append(linea)
    vaciar()
    return salida


def extraer(nombres=None):
    informes = json.loads((CARPETA / "originales_html/procedencia.json").read_text(encoding="utf-8"))
    ruta_verificacion = CARPETA / "originales_html/verificacion_extraccion.json"
    verificaciones = {v["archivo"]: v for v in json.loads(ruta_verificacion.read_text(encoding="utf-8"))} if ruta_verificacion.exists() else {}
    for informe in informes:
        if informe["estado"] != "descargada":
            continue
        parser = Parser()
        parser.feed((CARPETA / "originales_html" / informe["archivo"]).read_bytes().decode(informe["codificacion"]))
        nodos = list(parser.raiz.nodos())
        nombre = Path(informe["archivo"]).stem
        if nombre.endswith("_ficha") or (nombres and nombre not in nombres):
            continue
        ruta = CARPETA / "fuentes" / (nombre + ".md")
        from preparar_fragmentos import separar_documento
        if nombre in NUEVAS_FUENTES:
            metadatos, anterior = dict(NUEVAS_FUENTES[nombre]), ""
        else:
            metadatos, anterior = separar_documento(ruta.read_text(encoding="utf-8"))
        editorial = nombre == "agenesia_prevalencia_editorial_2020"
        if nombre.endswith("nidcr"):
            contenedor = next(n for n in nodos if "c-field--name-body" in clases(n))
            licencia = "Dominio público: texto institucional NIDCR; se excluyen imágenes"
            url_licencia = "https://www.nidcr.nih.gov/about-us/web-policies"
        elif nombre == "caries_medlineplus":
            contenedor = next(n for n in nodos if n.atributos.get("id") == "topic-summary")
            licencia = "Dominio público: introducción de tema de salud MedlinePlus; no incluye enciclopedia A.D.A.M."
            url_licencia = "https://medlineplus.gov/spanish/acercade/uso/usodecontenido/"
        elif editorial:
            ficha = CARPETA / "originales_html/agenesia_prevalencia_editorial_2020_ficha.html"
            parser_ficha = Parser()
            parser_ficha.feed(ficha.read_text(encoding="utf-8"))
            enlaces = [n.atributos.get("href", "") for n in parser_ficha.raiz.nodos() if n.tag == "a"]
            url_licencia = next(e for e in enlaces if re.search(r"creativecommons.org/licenses/by/4\.0", e))
            licencia = "CC BY 4.0"
            contenedor = parser.raiz
            metadatos["ficha_licencia_html"] = "originales_html/" + ficha.name
            metadatos["sha256_ficha_licencia"] = hashlib.sha256(ficha.read_bytes()).hexdigest()
            metadatos["url_texto_original"] = informe["url_final"]
        else:
            contenedor = next(n for n in nodos if "index,es" in clases(n))
            url_licencia = next(n.atributos["href"] for n in nodos if n.tag == "a" and "creativecommons.org/licenses/" in n.atributos.get("href", ""))
            licencia = "CC BY-NC-ND 3.0" if "by-nc-nd" in url_licencia else "CC BY-NC 3.0"

        lista = bloques_editoriales(nodos) if editorial else bloques(contenedor)
        if metadatos.get("secciones_incluir"):
            lista = seleccionar_secciones(lista, metadatos["secciones_incluir"])
        if nombre == "empastes_nidcr":
            lista = [(tipo, texto) for tipo, texto in lista if texto != "Pregunte al experto"
                     and not ("Lea la entrevista." in texto and "Jennifer Webster-Cyriaque" in texto)]
        if nombre == "enfermedad_encias_nidcr":
            lista = [(tipo, texto) for tipo, texto in lista if "configuración del reproductor de YouTube" not in texto]
        if not lista:
            raise ValueError(f"No se encontraron las secciones aprobadas de {nombre}.")
        if nombre == "caries_nidcr":
            # Se conserva el alcance de las seis secciones acordadas con el usuario.
            limite = next((j for j, (tipo, texto) in enumerate(lista)
                           if tipo == "h" and texto in {"Recursos adicionales", "Publicaciones relacionadas"}), len(lista))
            lista = lista[:limite]
            # No reescribir el documento inicial si sus palabras ya son las originales.
            limpio = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", anterior)
            limpio = "\n".join(l for l in limpio.splitlines() if not l.startswith("# "))
            limpio = re.sub(r"(?m)^\s*(?:#+ |[-*] )", "", limpio)
            compactar = lambda s: re.sub(r"\s+", "", s)
            if compactar(limpio) == compactar(" ".join(t for _, t in lista)):
                cuerpo = anterior + "\n"
            else:
                cuerpo = "# " + metadatos["titulo"] + "\n\n" + renderizar(lista)
        else:
            cuerpo = "# " + metadatos["titulo"] + "\n\n" + renderizar(lista)

        # Cada bloque debe aparecer en el texto del HTML, sin alterar sus palabras.
        # Los separadores de tabla y el espacio son únicamente representación.
        compactar = lambda s: re.sub(r"[\s|]+", "", s)
        texto_original = compactar(" ".join(t for _, t in bloques_editoriales(nodos))) if editorial else compactar(contenedor.texto())
        for _, texto in lista:
            if compactar(texto) not in texto_original:
                raise ValueError(f"Bloque no literal en {nombre}: {texto[:100]}")

        # Conservar también la versión sustituida para que la corrección sea revisable.
        archivo_anterior = CARPETA / "archivo_sintesis" / ruta.name
        if metadatos["tipo_contenido"] != "texto de la fuente" and not archivo_anterior.exists():
            archivo_anterior.parent.mkdir(exist_ok=True)
            archivo_anterior.write_text(ruta.read_text(encoding="utf-8"), encoding="utf-8")
        if nombre not in NUEVAS_FUENTES:
            for campo in ("alcance", "localizador", "grupo_contraste"):
                metadatos.pop(campo, None)
        autores = [n.atributos.get("content") for n in nodos
                   if n.tag == "meta" and n.atributos.get("name") == "citation_author"]
        metadatos.update({
            "tipo_contenido": "texto de la fuente", "verificacion_literal": True,
            "representacion": "Extracción del HTML, sin paráfrasis; solo formato y espacios.",
            "origen_html": "originales_html/" + informe["archivo"],
            "sha256_html": informe["sha256"], "licencia": licencia,
            "url_licencia": url_licencia,
            "alcance_extraccion": "Seis secciones: Aspectos generales a Consejos útiles" if nombre == "caries_nidcr" else str(contenedor.atributos),
        })
        if autores:
            metadatos["autores"] = autores
        if editorial:
            metadatos["representacion"] = "Transcripción del HTML editorial; unión de líneas y guiones de fin de línea de la maquetación. Sin paráfrasis ni correcciones clínicas."
        if metadatos.get("secciones_incluir"):
            metadatos["alcance_extraccion"] = metadatos["secciones_incluir"]
        ruta.write_text("---\n" + yaml.safe_dump(metadatos, allow_unicode=True, sort_keys=False).strip() + "\n---\n\n" + cuerpo, encoding="utf-8")
        verificaciones["fuentes/" + ruta.name] = {"archivo": "fuentes/" + ruta.name,
                               "sha256_html": informe["sha256"],
                               "sha256_cuerpo": hashlib.sha256(cuerpo.strip().encode("utf-8")).hexdigest(),
                               "bloques_extraidos": len(lista), "bloques_literales_comprobados": len(lista),
                               "licencia": licencia,
                               "normalizacion_maquetacion": editorial}
        print(nombre, len(lista), "bloques originales")
    (CARPETA / "originales_html/verificacion_extraccion.json").write_text(
        json.dumps(list(verificaciones.values()), ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    argumentos = argparse.ArgumentParser(description=__doc__)
    argumentos.add_argument("--solo", nargs="+")
    extraer(argumentos.parse_args().solo)
