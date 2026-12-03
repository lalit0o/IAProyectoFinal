"""Prototipo RAG dental: preguntas libres, E5 y Qwen local mediante Ollama.

Desde la raíz:
    python final_docker/ChatbotRAG/chat_terminal.py
    python final_docker/ChatbotRAG/chat_terminal.py --pregunta "¿Qué es una caries?"

Cada pregunta es independiente: este primer prototipo no guarda historial ni
resuelve referencias a turnos anteriores. No recibe ni analiza fotografías.
"""

import argparse
import re
import unicodedata
from pathlib import Path
from time import perf_counter

import numpy as np

if __package__:
    from .comparar_generacion import OPCIONES, RESPUESTA_INSUFICIENTE, api, generar, leer
    from .verificar_respaldo import revisar_respaldo
else:
    from comparar_generacion import OPCIONES, RESPUESTA_INSUFICIENTE, api, generar, leer
    from verificar_respaldo import revisar_respaldo


CARPETA = Path(__file__).resolve().parent
MODELO_BUSQUEDA = "intfloat/multilingual-e5-small"
MODELO_RESPUESTA = "qwen3.5:4b"
VERSION_BUSQUEDA = "9"
VOCABULARIO = leer(CARPETA / "vocabulario_dental.json")
CONSULTAS_BASE = {
    "Caries": "caries dental", "Calculus": "sarro dental", "Gingivitis": "gingivitis",
    "Hypodontia": "agenesia dental", "Mouth Ulcer": "úlceras bucales aftas",
    "Tooth Discoloration": "manchas en los dientes",
}


def normalizar(texto):
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower()) if not unicodedata.combining(c))


def contextualizar_pregunta(pregunta, categoria):
    """Resuelve solo referencias genéricas al resultado, sin interpretar síntomas.

    Una petición de confirmar un diagnóstico o una pregunta con tema explícito
    conserva su texto. La reformulación no contiene ninguna respuesta clínica.
    """
    texto = normalizar(pregunta).strip(" ¿?¡!.\n\t")
    patron = (r"(?:que significa|que quiere decir|como interpreto|como entender) "
              r"(?:este|el|mi) resultado(?: del (?:modelo|analisis))?")
    if re.fullmatch(patron, texto):
        return f"¿Qué es {VOCABULARIO[categoria]['nombre']}?"
    return pregunta


def temas_busqueda(pregunta, categoria):
    # Son grupos temáticos para recuperar, no equivalencias clínicas: por
    # ejemplo, herpes y aftas pertenecen al ámbito de lesiones, pero son distintos.
    detectadas = [clave for clave, datos in VOCABULARIO.items()
                  if any(re.search(r"\b" + re.escape(alias) + r"\b", normalizar(pregunta))
                         for alias in datos["alias"])]
    return detectadas or [categoria]


def intenciones_busqueda(pregunta):
    texto = normalizar(pregunta)
    patrones = (
        (r"duel|dolor|molest|sangr|sintoma|sensib|asintomatic", "síntomas dolor molestias"),
        (r"por que|causa|origen|se forman|se manchan", "causas origen"),
        (r"que es\b|que son\b|que significa|en que consiste|cuenta como|se considera|quiere decir|es lo mismo|eso es", "definición aspectos generales"),
        (r"contagi|transmit", "contagio"),
        (r"quita|elimin|trat|curar", "tratamiento eliminación"),
        (r"tapar|tapa\b|empast|relleno", "empaste relleno dental"),
        (r"revert|reversib|deten|frenar", "revertir detener etapas tempranas"),
        (r"apenas.{0,12}empiez|empezando|incipient|tempran|etapa inicial|inicios|recien.{0,12}comienz|antes.{0,35}agujero", "lesión inicial etapas tempranas"),
        (r"preven|evit|cuidar", "prevención cuidados"),
    )
    return " ".join(etiqueta for patron, etiqueta in patrones if re.search(patron, texto))


def consulta_busqueda(pregunta, categoria):
    temas = temas_busqueda(pregunta, categoria)
    return "query: " + "; ".join(VOCABULARIO[c]["nombre"] for c in temas) + " " + intenciones_busqueda(pregunta) + ". " + pregunta


def consulta_alternativa(pregunta, categoria):
    intencion = intenciones_busqueda(pregunta)
    if not intencion:
        return None
    return "query: " + "; ".join(CONSULTAS_BASE[c] for c in temas_busqueda(pregunta, categoria)) + " " + intencion


def consulta_etapa_temprana(pregunta, categoria):
    # Expansión temática, sin afirmar que un caso concreto sea reversible.
    # Permite encontrar cómo describen las fuentes una lesión inicial aunque
    # el usuario diga 'apenas empieza' o pregunte por 'tapar' el diente.
    if ("Caries" in temas_busqueda(pregunta, categoria)
            and "etapas tempranas" in intenciones_busqueda(pregunta)):
        return "query: caries dental temprana tratamiento esmalte repararse rellenos"
    return None


def comparacion_conceptual(pregunta):
    return bool(re.search(r"cuenta como|es lo mismo|eso es|diferencia|equivale", normalizar(pregunta)))


def normalizar_lexico(texto):
    texto = normalizar(texto)
    return re.sub(r"\bdentari[oa]s?\b", "dental", texto)


def pregunta_educativa(pregunta, categoria):
    """Aclara comparaciones generales sin reformular decisiones personales.

    Solo cambia la pregunta, nunca añade una respuesta ni altera los fragmentos.
    La pregunta original se conserva en el informe de la consulta.
    """
    contextualizada = contextualizar_pregunta(pregunta, categoria)
    if contextualizada != pregunta:
        return contextualizada
    texto = normalizar(pregunta)
    temas = temas_busqueda(pregunta, categoria)
    if (comparacion_conceptual(pregunta) and "Hypodontia" in temas
            and re.search(r"sacaron|quitaron|extracci|extraj|quitado|sacado", texto)
            and not re.search(r"seguro|confirm|foto|diagnostic|necesito|tengo", texto)):
        return "¿Cuál es la diferencia conceptual entre agenesia dental y extracción de un diente?"
    if (consulta_etapa_temprana(pregunta, categoria)
            and re.search(r"tapa|empast|relleno|tratamiento|arregl|siempre|necesita", texto)
            and not re.search(r"\bmi\b|\bme\b|tengo|debo|puedo|necesito|foto|diagnostic|confirm|dosis|medic|antibi", texto)):
        return "¿Qué opciones generales de tratamiento describen las fuentes para las caries en etapas tempranas y las cavidades ya formadas?"
    return pregunta


class BuscadorDental:
    def __init__(self, ruta=None, modelo=None, categoria="Caries", solo_local=False):
        if categoria not in VOCABULARIO:
            raise ValueError("Categoría dental desconocida.")
        self.categoria = categoria
        self.fragmentos = leer(ruta or CARPETA / "fragmentos/corpus_dental.json")
        if any(f.get("tipo_contenido") != "texto de la fuente" for f in self.fragmentos):
            raise ValueError("El corpus contiene síntesis. Regenera con preparar_fragmentos.py --todas antes de consultar.")
        if not self.fragmentos:
            raise ValueError("No hay fragmentos. Ejecuta preparar_fragmentos.py --todas.")
        if modelo is None:
            from sentence_transformers import SentenceTransformer
            modelo = SentenceTransformer(MODELO_BUSQUEDA, device="cpu", local_files_only=solo_local)
        self.modelo = modelo
        textos = ["passage: " + f.get("titulo", "") + ". " + f["seccion"] + ". " + f["texto"]
                  for f in self.fragmentos]
        for fragmento, texto in zip(self.fragmentos, textos):
            if len(modelo.tokenizer.encode(texto, truncation=False)) > modelo.max_seq_length:
                raise ValueError(f"El fragmento {fragmento['id']} supera el límite de E5.")
        self.vectores = modelo.encode(textos, normalize_embeddings=True, show_progress_bar=False)
        # Para comparar conceptos, complementar E5 con coincidencias del cuerpo.
        # Así el título repetido de un artículo técnico no domina todos sus
        # párrafos sobre la definición buscada. No se fijan documentos ni IDs.
        from sklearn.feature_extraction.text import TfidfVectorizer
        self.vectorizador_lexico = TfidfVectorizer(
            preprocessor=normalizar_lexico, ngram_range=(1, 2), sublinear_tf=True,
            stop_words=["a", "al", "como", "con", "de", "del", "el", "en", "es", "eso",
                        "la", "las", "lo", "los", "me", "mi", "o", "para", "por", "que",
                        "se", "si", "un", "una", "y"])
        self.indice_lexico = self.vectorizador_lexico.fit_transform([f["texto"] for f in self.fragmentos])

    def buscar(self, pregunta):
        pregunta = pregunta.strip()
        if not pregunta:
            raise ValueError("Escribe una pregunta antes de buscar.")
        consulta = contextualizar_pregunta(pregunta, self.categoria)
        entrada = consulta_busqueda(consulta, self.categoria)
        if len(self.modelo.tokenizer.encode(entrada, truncation=False)) > self.modelo.max_seq_length:
            raise ValueError("La pregunta supera el límite de E5. Escríbela de forma más breve.")
        alternativa = consulta_alternativa(consulta, self.categoria)
        etapa = consulta_etapa_temprana(consulta, self.categoria)
        entradas = list(dict.fromkeys(q for q in (entrada, alternativa, etapa) if q))
        vectores = self.modelo.encode(entradas, normalize_embeddings=True, show_progress_bar=False)
        similitudes_por_consulta = self.vectores @ vectores.T
        ordenes = [np.argsort(-similitudes_por_consulta[:, j], kind="stable") for j in range(len(entradas))]
        if comparacion_conceptual(consulta):
            temas = temas_busqueda(consulta, self.categoria)
            texto_lexico = consulta + " " + " ".join(VOCABULARIO[c]["nombre"] for c in temas)
            vector_lexico = self.vectorizador_lexico.transform([texto_lexico])
            puntuaciones = (self.indice_lexico @ vector_lexico.T).toarray().ravel()
            positivos = np.flatnonzero(puntuaciones > 0)
            if len(positivos):
                ordenes.append(positivos[np.argsort(-puntuaciones[positivos], kind="stable")])
        if consulta != pregunta:
            # Para explicar la etiqueta, recuperar únicamente documentos que
            # declaran ese tema. Las preguntas explícitas siguen buscando en
            # todo el corpus y pueden hablar de otra categoría.
            elegibles = {i for i, f in enumerate(self.fragmentos)
                         if self.categoria in f.get("categorias_modelo", [f.get("categoria_modelo")])}
            ordenes = [np.array([i for i in orden if i in elegibles], dtype=int) for orden in ordenes]
            if not elegibles:
                return []
        fusion = np.zeros(len(self.fragmentos))
        for orden_consulta in ordenes:
            for posicion, indice in enumerate(orden_consulta[:40]):
                fusion[indice] += 1 / (60 + posicion + 1)
        # Un candidato por formulación; después completar por fusión de rangos.
        primeros = list(dict.fromkeys(int(o[0]) for o in ordenes))
        candidatos = set(int(i) for orden_consulta in ordenes for i in orden_consulta)
        orden = primeros + [int(i) for i in np.argsort(-fusion, kind="stable")
                            if i in candidatos and i not in primeros]
        similitudes = similitudes_por_consulta[:, 0]
        indices = []
        ampliados = set()
        for indice in orden:
            if len(indices) >= 3:
                break
            if indice in indices:
                continue
            indices.append(indice)
            fuente = self.fragmentos[indice].get("fuente_id")
            grupo = self.fragmentos[indice].get("grupo_contraste")
            if grupo and len(indices) < 3:
                relacionado = next((i for i in orden if i not in indices
                                    and self.fragmentos[i].get("grupo_contraste") == grupo
                                    and self.fragmentos[i].get("fuente_id") != fuente), None)
                if relacionado is not None:
                    indices.append(relacionado)
                    ampliados.add(relacionado)
        return [{**self.fragmentos[i], "similitud": float(similitudes[i]),
                 "puntuacion_fusion": float(fusion[i]),
                 "incluido_por_contraste": i in ampliados} for i in indices]


# Compatibilidad con los primeros ejercicios y sus pruebas.
BuscadorCaries = BuscadorDental


def responder(pregunta, buscador):
    inicio = perf_counter()
    fragmentos = buscador.buscar(pregunta)
    tiempo_busqueda = perf_counter() - inicio
    pregunta_contextualizada = pregunta_educativa(pregunta, buscador.categoria)
    reformulada = pregunta_contextualizada != pregunta
    caso = {
        "id": "pregunta_terminal",
        "pregunta": pregunta_contextualizada,
        "pregunta_original": pregunta,
        "explicacion_general_resultado": contextualizar_pregunta(pregunta, buscador.categoria) != pregunta,
        # Una intención de búsqueda no prueba que la consulta sea educativa:
        # las decisiones personales y las dosis mantienen el prompt general.
        "comparacion_conceptual": reformulada and comparacion_conceptual(pregunta),
        "consulta_etapa_temprana": reformulada and consulta_etapa_temprana(pregunta, buscador.categoria) is not None,
        "categoria_modelo": buscador.categoria,
        "fragmentos": fragmentos,
    }
    resultado = generar(
        MODELO_RESPUESTA, caso, razonamiento=False,
        opciones={**OPCIONES, "num_predict": 768},
    )
    if resultado.get("respuesta_validada") is None and resultado.get("problemas_formato"):
        # Un único reintento para formato/citas, nunca para forzar que una
        # abstención válida sea positiva ni para saltarse el segundo revisor.
        primer_intento = resultado
        resultado = generar(
            MODELO_RESPUESTA, {**caso, "correccion_formato": primer_intento["problemas_formato"]},
            razonamiento=False, opciones={**OPCIONES, "num_predict": 768},
        )
        resultado["primer_intento_formato"] = primer_intento
    validada = resultado.get("respuesta_validada")
    if validada is not None and validada["informacion_suficiente"]:
        inicio_revision = perf_counter()
        try:
            revision = revisar_respaldo(MODELO_RESPUESTA, caso["pregunta"], validada, fragmentos,
                                       categoria_modelo=buscador.categoria)
            resultado["verificacion_respaldo"] = revision
            if not revision["respaldada"]:
                resultado["respuesta_validada"] = None
                resultado["fuentes_enlaces"] = []
                resultado.setdefault("problemas_formato", []).append(
                    "La revisión de respaldo bloqueó la explicación; no implica falta de fuentes.")
        except (ValueError, RuntimeError, KeyError, TypeError) as error:
            # Si no se puede revisar, no exponer la explicación sin verificar.
            resultado["respuesta_validada"] = None
            resultado["fuentes_enlaces"] = []
            resultado.setdefault("problemas_formato", []).append(f"No se pudo verificar el respaldo: {error}")
        resultado["segundos_verificacion"] = perf_counter() - inicio_revision
    return {
        "pregunta": pregunta,
        "pregunta_contextualizada": caso["pregunta"],
        "version_busqueda": VERSION_BUSQUEDA,
        "fragmentos": fragmentos,
        "resultado": resultado,
        "segundos_busqueda": tiempo_busqueda,
        "segundos_total": perf_counter() - inicio,
    }


def mostrar(consulta):
    print("\nFragmentos recuperados:")
    for f in consulta["fragmentos"]:
        print(f"\n  {f['id']} | {f['seccion']} | similitud {f['similitud']:.4f}")
        print(f"  {f.get('titulo', '')} | {f.get('tipo_contenido', 'texto de la fuente')}")
        if f.get("incluido_por_contraste"):
            print("  Incluido para contrastar criterios de otra fuente.")
        print(f"  {f['texto']}")
    print("\nLa similitud ordena resultados; no es una probabilidad ni garantiza respaldo.")

    resultado = consulta["resultado"]
    respuesta = resultado["respuesta_validada"]
    print("\nRespuesta:")
    if respuesta is None:
        print("No se muestra la respuesta: falló la comprobación de formato, citas o completitud.")
        for problema in resultado["problemas_formato"]:
            print(f"  - {problema}")
        if resultado["truncada"]:
            print("  - La generación se interrumpió por el límite de tokens.")
    else:
        print(respuesta["respuesta"])
        for evidencia in respuesta["evidencias"]:
            fragmento = next(f for f in consulta["fragmentos"] if f["id"] == evidencia["fragmento_id"])
            tipo = fragmento.get("tipo_contenido", "texto de la fuente")
            print(f"\nEvidencia del corpus [{evidencia['fragmento_id']}; {tipo}]: {evidencia['cita']}")
        if resultado["fuentes_enlaces"]:
            print("\nFuentes utilizadas:")
            for url in resultado["fuentes_enlaces"]:
                print(f"  {url}")
    print(f"\nBúsqueda: {consulta['segundos_busqueda']:.3f} s | "
          f"Qwen: {resultado['segundos_pared']:.2f} s | "
          f"Revisión: {resultado.get('segundos_verificacion', 0):.2f} s | Total: {consulta['segundos_total']:.2f} s")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pregunta", help="Ejecutar una consulta y salir; si se omite, abre el modo interactivo.")
    parser.add_argument("--categoria", choices=list(VOCABULARIO), default="Caries", help="Etiqueta predicha; no limita el corpus a ese tema.")
    argumentos = parser.parse_args()
    if argumentos.pregunta is not None and not argumentos.pregunta.strip():
        parser.error("--pregunta no puede estar vacía.")
    try:
        instalados = {m["name"] for m in api("/tags")["models"]}
        if MODELO_RESPUESTA not in instalados:
            raise ValueError(f"Falta el modelo local. Ejecuta: ollama pull {MODELO_RESPUESTA}")
        print("Preparando E5 y el corpus dental...", flush=True)
        inicio = perf_counter()
        buscador = BuscadorDental(categoria=argumentos.categoria)
        print(f"Índice listo: {len(buscador.fragmentos)} fragmentos en {perf_counter() - inicio:.2f} s.")
        print(f"Categoría del modelo: {argumentos.categoria}. Es una etiqueta, no un diagnóstico confirmado.")
        print("Prototipo de revisión: las citas literales no garantizan fidelidad de toda la explicación.")
        if argumentos.pregunta is not None:
            mostrar(responder(argumentos.pregunta.strip(), buscador))
            return
        print("Escribe una pregunta completa por turno. No se guarda historial. Usa /salir para terminar.")
        while True:
            pregunta = input("\nTú: ").strip()
            if pregunta.lower() in {"/salir", "salir", "exit"}:
                break
            if not pregunta:
                continue
            try:
                mostrar(responder(pregunta, buscador))
            except (ValueError, RuntimeError) as error:
                print(f"No se pudo completar la consulta: {error}")
    except (EOFError, KeyboardInterrupt):
        print("\nChat terminado.")
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"Error: {error}\n")


if __name__ == "__main__":
    main()
