"""Prototipo RAG dental: preguntas libres, E5 y Qwen local mediante Ollama.

Desde la raíz:
    python final_docker/ChatbotRAG/chat_terminal.py
    python final_docker/ChatbotRAG/chat_terminal.py --pregunta "¿Qué es una caries?"

Cada pregunta es independiente: este primer prototipo no guarda historial ni
resuelve referencias a turnos anteriores. No recibe ni analiza fotografías.
"""

import argparse
from copy import deepcopy
import re
import unicodedata
from pathlib import Path
from time import perf_counter

import numpy as np

if __package__:
    from .comparar_generacion import OPCIONES, RESPUESTA_INSUFICIENTE, RESPUESTA_DIAGNOSTICO_PERSONAL, RESPUESTA_DECISION_INDIVIDUAL, api, generar, leer, limite_consulta
    from .verificar_respaldo import revisar_respaldo
    from .revisar_abstencion import revisar_abstencion
else:
    from comparar_generacion import OPCIONES, RESPUESTA_INSUFICIENTE, RESPUESTA_DIAGNOSTICO_PERSONAL, RESPUESTA_DECISION_INDIVIDUAL, api, generar, leer, limite_consulta
    from verificar_respaldo import revisar_respaldo
    from revisar_abstencion import revisar_abstencion


CARPETA = Path(__file__).resolve().parent
MODELO_BUSQUEDA = "intfloat/multilingual-e5-small"
MODELO_RESPUESTA = "qwen3.5:4b"
VERSION_BUSQUEDA = "17"
VERSION_GUARDIA_DIAGNOSTICO = "2"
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
    causas = (r"(?:que puede causar|que causa|cuales son las causas de) "
              r"(?:este|el) (?:problema|resultado)")
    if re.fullmatch(causas, texto):
        return f"¿Cuáles son las causas o factores que contribuyen a {VOCABULARIO[categoria]['nombre']}?"
    return pregunta


def temas_explicitos(pregunta):
    # Son grupos temáticos para recuperar, no equivalencias clínicas: por
    # ejemplo, herpes y aftas pertenecen al ámbito de lesiones, pero son distintos.
    detectadas = [clave for clave, datos in VOCABULARIO.items()
                  if any(re.search(r"\b" + re.escape(alias) + r"\b", normalizar(pregunta))
                         for alias in datos["alias"])]
    return detectadas


def temas_busqueda(pregunta, categoria):
    return temas_explicitos(pregunta) or [categoria]


def es_definicion_general(pregunta):
    """Solo una definición explícita de un término, sin otras subpreguntas."""
    texto = normalizar(pregunta).strip(" ¿?¡!.\n\t")
    temas = "|".join(re.escape(normalizar(alias)) for datos in VOCABULARIO.values() for alias in datos["alias"])
    return bool(re.fullmatch(
        r"(?:que es|que son|que significa|en que consiste)\s+"
        r"(?:(?:el|la|los|las|un|una)\s+)?(?:" + temas + r")", texto))


def requiere_preservar_etapa(pregunta, categoria):
    """Orientar la redacción, conservando condiciones que debe aportar la fuente."""
    return bool(re.search(r"\bfluor\b", normalizar(pregunta)) and "Caries" in temas_busqueda(pregunta, categoria))


def intenciones_busqueda(pregunta):
    texto = normalizar(pregunta)
    patrones = (
        (r"duel|dolor|molest|sangr|sintoma|sensib|asintomatic", "síntomas dolor molestias"),
        (r"por que|causa|origen|se forman|se manchan", "causas origen"),
        (r"que es\b|que son\b|que significa|en que consiste|caracteriz|cuenta como|se considera|quiere decir|es lo mismo|eso es|diferencia|compara", "definición aspectos generales"),
        (r"contagi|transmit", "contagio"),
        (r"quita|elimin|trat|curar", "tratamiento eliminación"),
        (r"tapar|tapa\b|empast|relleno", "empaste relleno dental"),
        (r"revert|reversib|deten|frenar", "revertir detener etapas tempranas"),
        (r"apenas.{0,12}empiez|empezando|incipient|tempran|etapa inicial|inicios|recien.{0,12}comienz|antes.{0,35}agujero", "lesión inicial etapas tempranas"),
        (r"preven|evit|cuid|mantener.{0,35}san", "prevención cuidados"),
        (r"cuanto.{0,15}(?:dura|tarda)|duracion|(?:cuanto|que) tiempo|desaparec|recuperacion|evoluciona", "duración evolución recuperación"),
    )
    return " ".join(etiqueta for patron, etiqueta in patrones if re.search(patron, texto))


def consulta_busqueda(pregunta, categoria):
    temas = temas_busqueda(pregunta, categoria)
    return "query: " + "; ".join(VOCABULARIO[c]["nombre"] for c in temas) + " " + intenciones_busqueda(pregunta) + ". " + pregunta


def consulta_alternativa(pregunta, categoria):
    intencion = intenciones_busqueda(pregunta)
    if not intencion:
        return None
    if "prevención" in intencion:
        # Muchas guías expresan la prevención como mantener la salud o cuidados,
        # sin repetir el nombre de la enfermedad en cada párrafo.
        intencion += " consejos útiles higiene mantener la salud"
    return "query: " + "; ".join(CONSULTAS_BASE[c] for c in temas_busqueda(pregunta, categoria)) + " " + intencion


def tema_actual(pregunta):
    """Retirar solo un preámbulo explícito de cambio de tema para recuperar.

    El generador y el revisor siguen recibiendo la pregunta ORIGINAL completa.
    No se eliminan cláusulas de precio, dosis ni otras subpreguntas.
    """
    cambio = re.match(r"\s*(?:dejando\b[^,;.!?]{1,100}\bde lado|en (?:lugar|vez) de\b[^,;.!?]{1,100}|cambiando de tema)\s*[,;:]\s*", pregunta, re.IGNORECASE)
    return pregunta[cambio.end():] if cambio else pregunta


def consulta_etapa_temprana(pregunta, categoria):
    # Expansión temática, sin afirmar que un caso concreto sea reversible.
    # Permite encontrar cómo describen las fuentes una lesión inicial aunque
    # el usuario diga 'apenas empieza' o pregunte por 'tapar' el diente.
    if ("Caries" in temas_busqueda(pregunta, categoria)
            and "etapas tempranas" in intenciones_busqueda(pregunta)):
        # Una definición de fase necesita su descripción, además de las
        # opciones terapéuticas recuperadas para preguntas de tratamiento.
        if "definición" in intenciones_busqueda(pregunta):
            return "query: caries dental lesión inicial pérdida minerales esmalte mancha blanca antes agujero"
        return "query: caries dental temprana tratamiento esmalte repararse rellenos"
    return None


def comparacion_conceptual(pregunta):
    return bool(re.search(r"cuenta como|es lo mismo|eso es|diferencia|equivale", normalizar(pregunta)))


def normalizar_lexico(texto):
    texto = normalizar(texto)
    return re.sub(r"\bdentari[oa]s?\b", "dental", texto)


def afinidad_intencion(pregunta, seccion):
    """Señal de pertinencia de la sección, sin seleccionar fuentes ni respuestas."""
    intenciones = normalizar(intenciones_busqueda(pregunta))
    seccion = normalizar(seccion)
    patrones = (
        ("prevencion", r"preven|consejos|cuidado|higiene|cepill|limpie"),
        ("sintomas", r"sintoma|senal"),
        ("causas", r"causa|riesgo|origen"),
        ("definicion", r"aspectos generales|descripcion|que es|introduccion"),
        ("tratamiento", r"tratamiento|manejo"),
        ("contagio", r"causa|contagi|transmi"),
        ("duracion", r"tratamiento|sintoma|evoluc|pronost|duracion"),
    )
    return float(any(intencion in intenciones and re.search(patron, seccion)
                     for intencion, patron in patrones))


def pregunta_educativa(pregunta, categoria):
    """Conserva la solicitud completa; solo resuelve referencias al resultado.

    Las expansiones de búsqueda pertenecen al recuperador. Sustituir aquí una
    consulta por su tema general puede borrar precios, fármacos o subpreguntas,
    y el revisor debe evaluar la misma solicitud que recibió el generador.
    """
    return contextualizar_pregunta(pregunta, categoria)


def pide_diagnostico_personal(pregunta):
    texto = normalizar(pregunta).strip(" ¿?¡!.\n\t")
    etiquetas = "|".join(re.escape(alias) for datos in VOCABULARIO.values() for alias in datos["alias"])
    confirma_etiqueta = re.search(
        r"\bconfirm(?:a|as|ar|e|es|en)(?:me)?\b.{0,35}\b(?:que|si)\s+"
        r"(?:no\s+)?(?:es|son|tengo|tenga|padezco|se trata de)\s+(?:un[ao]?\s+)?(?:" + etiquetas + r")\b", texto)
    datos_propios = re.search(
        r"\btengo\b|\bme\s+falt(?:a|an)\b|\bmis?\s+(?:dientes?|muelas?|encias|llagas?|lesiones?|foto|imagen)\b", texto)
    return bool(re.fullmatch(
        r"(?:que (?:es (?:lo que )?)?tengo|que enfermedad tengo|cual es mi diagnostico)"
        r"(?: (?:en (?:la boca|las encias|los dientes)|segun (?:(?:la|mi|esta) (?:foto|imagen)|el resultado)))?", texto)
        or re.fullmatch(r"(?:entonces|o sea) tengo (?:" + etiquetas + r")", texto)
        or re.search(r"(?:foto|imagen).{0,35}(?:confirma|demuestra).{0,20}\btengo\b", texto)
        or re.search(r"\b(?:mis?|estas?|estos?)\s+(?:llagas?|aftas?|ulceras?|lesiones?|heridas?|ampollas?)\b.{0,50}\bcontagios[oa]s?\b", texto)
        or (confirma_etiqueta and datos_propios))


def pide_decision_individual(pregunta):
    """Detectar solicitudes explícitas de elegir un tratamiento personal.

    Es una restricción adicional para patrones conocidos, no un clasificador
    exhaustivo. Las demás preguntas siguen sujetas a fuentes y revisión.
    """
    texto = normalizar(pregunta)
    if re.search(r"preguntar.{0,30}dentista|preguntarle.{0,30}dentista", texto):
        return False
    decision = re.search(r"\bdebo\b|\bnecesito\b|\bpuedo\s+(?:evitar|tomar|usar|dejar|hacerme|ponerme|seguir)", texto)
    tratamiento = re.search(r"empast|tap(?:ar|en)|rellen|endodon|cirug|operar|medicamento|dosis|antibi|amoxicil", texto)
    return bool(decision and tratamiento)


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
        # Complementar E5 con coincidencias del cuerpo para cualquier consulta.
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
        # Si el tema solo es implícito, la etiqueta inicial puede sesgar la
        # búsqueda. Conservar también la consulta sin prefijarle esa etiqueta.
        actual = tema_actual(consulta)
        sin_etiqueta = "query: " + actual if actual != consulta or not temas_explicitos(consulta) else None
        entradas = list(dict.fromkeys(q for q in (entrada, alternativa, etapa, sin_etiqueta) if q))
        vectores = self.modelo.encode(entradas, normalize_embeddings=True, show_progress_bar=False)
        similitudes_por_consulta = self.vectores @ vectores.T
        ordenes = [np.argsort(-similitudes_por_consulta[:, j], kind="stable") for j in range(len(entradas))]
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
        for j, orden_consulta in enumerate(ordenes):
            peso = 1.0 if j < len(entradas) else .35
            for posicion, indice in enumerate(orden_consulta[:40]):
                fusion[indice] += peso / (60 + posicion + 1)
        # Revisar hasta 40 candidatos de cada señal antes de elegir el contexto.
        # La coincidencia de tema e intención es una preferencia, no un filtro:
        # una pregunta explícita puede cambiar de tema o contrastar categorías.
        candidatos = {int(i) for o in ordenes for i in o[:40]}
        reranking = fusion / max(float(fusion.max()), 1e-12)
        for i in candidatos:
            f = self.fragmentos[i]
            categorias = f.get("categorias_modelo", [f.get("categoria_modelo")])
            tema = float(any(t in categorias for t in temas))
            intencion = afinidad_intencion(consulta, f["seccion"])
            reranking[i] += .15 * tema + .5 * tema * intencion
        orden = [int(i) for i in np.argsort(-reranking, kind="stable") if i in candidatos]
        # Conservar la evidencia de la formulación original y la expansión de
        # etapa inicial. En prevención se prioriza el reordenamiento de cuidados.
        reservados = []
        if "prevención" not in intenciones_busqueda(consulta) and len(ordenes[0]):
            reservados.append(int(ordenes[0][0]))
        if etapa:
            orden_etapa = ordenes[entradas.index(etapa)]
            if len(orden_etapa):
                reservados.append(int(orden_etapa[0]))
        if sin_etiqueta:
            orden_libre = ordenes[entradas.index(sin_etiqueta)]
            if len(orden_libre):
                reservados.append(int(orden_libre[0]))
        orden = list(dict.fromkeys(reservados + orden))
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
        contexto = set()
        if indices:
            # Reservar primero la evidencia principal. Después completar una
            # oración cortada o el inicio de una sección de causas/cuidados, sin unir
            # ni reescribir citas: máximo seis fragmentos/1800 tokens E5.
            ampliados_indices = []
            seleccionados = set(indices)
            tokens = sum(len(self.modelo.tokenizer.encode(self.fragmentos[i]["texto"], truncation=False))
                         for i in indices)
            prevencion = "prevención" in intenciones_busqueda(consulta)
            causas = "causas" in intenciones_busqueda(consulta)
            for i in indices:
                f = self.fragmentos[i]
                inicio_seccion = next((j for j, otro in enumerate(self.fragmentos)
                                       if f.get("fuente_id")
                                       and otro.get("fuente_id") == f["fuente_id"]
                                       and otro["seccion"] == f["seccion"]), i)
                apertura = inicio_seccion if causas or (prevencion and afinidad_intencion(consulta, f["seccion"])) else i
                siguiente = i
                if (f.get("fuente_id") and i + 1 < len(self.fragmentos)
                        and not re.search(r"[.!?;:»”\)\]]$", f["texto"].rstrip())):
                    vecino = self.fragmentos[i + 1]
                    if vecino.get("fuente_id") == f["fuente_id"] and vecino["seccion"] == f["seccion"]:
                        siguiente = i + 1
                # Completar una oración cortada tiene prioridad sobre añadir
                # la introducción general; los principales ya están reservados.
                for j in dict.fromkeys([siguiente, apertura]):
                    if j not in seleccionados:
                        texto = self.fragmentos[j]["texto"]
                        longitud = len(self.modelo.tokenizer.encode(texto, truncation=False))
                        if len(seleccionados) >= 6 or tokens + longitud > 1800:
                            continue
                        seleccionados.add(j)
                        tokens += longitud
                        contexto.add(j)
                ampliados_indices.extend(j for j in (apertura, i, siguiente) if j in seleccionados)
            indices = list(dict.fromkeys(ampliados_indices))
        # Un contraste como "el otro grupo" necesita su antecedente. Añadir
        # hasta dos pasajes previos de la MISMA sección, sin desplazar los
        # principales ni superar los límites existentes del contexto.
        seleccionados = set(indices)
        antecedentes_agregados = False
        tokens = sum(len(self.modelo.tokenizer.encode(self.fragmentos[i]["texto"], truncation=False)) for i in indices)
        for i in list(indices):
            f = self.fragmentos[i]
            if not f.get("fuente_id") or not re.match(
                    r"\s*(?:el otro|la otra|los otros|las otras)\s+(?:grupo|tipo|forma|clase)", f["texto"], re.IGNORECASE):
                continue
            for j in range(max(0, i - 2), i):
                anterior = self.fragmentos[j]
                if anterior.get("fuente_id") != f["fuente_id"] or anterior["seccion"] != f["seccion"]:
                    continue
                longitud = len(self.modelo.tokenizer.encode(anterior["texto"], truncation=False))
                if j not in seleccionados and len(seleccionados) < 6 and tokens + longitud <= 1800:
                    indices.append(j)
                    seleccionados.add(j)
                    contexto.add(j)
                    tokens += longitud
                    antecedentes_agregados = True
        # El ranking decide qué recuperar; la lectura conserva el orden de
        # cada documento para no presentar una clasificación antes del concepto.
        if antecedentes_agregados:
            fuentes = list(dict.fromkeys(self.fragmentos[i].get("fuente_id") or self.fragmentos[i]["id"] for i in indices))
            indices.sort(key=lambda i: (fuentes.index(self.fragmentos[i].get("fuente_id") or self.fragmentos[i]["id"]), i))
        return [{**self.fragmentos[i], "similitud": float(similitudes[i]),
                 "puntuacion_fusion": float(fusion[i]),
                 "puntuacion_reordenada": float(reranking[i]),
                 "incluido_por_contexto": i in contexto,
                 "incluido_por_contraste": i in ampliados} for i in indices]


# Compatibilidad con los primeros ejercicios y sus pruebas.
BuscadorCaries = BuscadorDental


@limite_consulta(segundos=600)
def responder(pregunta, buscador, *, revisar_abstenciones=False):
    inicio = perf_counter()
    diagnostico_personal = pide_diagnostico_personal(pregunta)
    if diagnostico_personal or pide_decision_individual(pregunta):
        validada = {"informacion_suficiente": False,
                    "respuesta": RESPUESTA_DIAGNOSTICO_PERSONAL if diagnostico_personal else RESPUESTA_DECISION_INDIVIDUAL,
                    "evidencias": []}
        return {"pregunta": pregunta, "pregunta_contextualizada": pregunta,
                "version_busqueda": VERSION_BUSQUEDA, "version_guardia_diagnostico": VERSION_GUARDIA_DIAGNOSTICO, "fragmentos": [],
                "segundos_busqueda": 0, "segundos_total": perf_counter() - inicio,
                "resultado": {"respuesta": validada, "respuesta_validada": validada,
                              "fuentes_enlaces": [], "problemas_formato": [], "estructura_valida": True,
                              "truncada": False, "segundos_pared": 0,
                              "motivo_abstencion": "diagnostico_personal" if diagnostico_personal else "solicitud_explicita_de_decision_individual"}}
    fragmentos = buscador.buscar(pregunta)
    tiempo_busqueda = perf_counter() - inicio
    pregunta_contextualizada = pregunta_educativa(pregunta, buscador.categoria)
    reformulada = pregunta_contextualizada != pregunta
    caso = {
        "id": "pregunta_terminal",
        "pregunta": pregunta_contextualizada,
        "pregunta_original": pregunta,
        "explicacion_general_resultado": reformulada and pregunta_contextualizada.startswith("¿Qué es "),
        "definicion_general": not reformulada and es_definicion_general(pregunta),
        "preservar_etapa": requiere_preservar_etapa(pregunta, buscador.categoria),
        # Una intención de búsqueda no prueba que la consulta sea educativa:
        # las decisiones personales y las dosis mantienen el prompt general.
        "comparacion_conceptual": reformulada and comparacion_conceptual(pregunta),
        "consulta_etapa_temprana": reformulada and consulta_etapa_temprana(pregunta, buscador.categoria) is not None,
        "categoria_modelo": buscador.categoria,
        "temas_dentales_explicitos": temas_explicitos(pregunta),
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
            MODELO_RESPUESTA, {**caso, "correccion_formato": primer_intento["problemas_formato"],
                              "intento_anterior_invalido": primer_intento.get("respuesta")},
            razonamiento=False, opciones={**OPCIONES, "num_predict": 768},
        )
        resultado["primer_intento_formato"] = primer_intento
    validada = resultado.get("respuesta_validada")
    abstencion_original = None
    if (revisar_abstenciones and fragmentos and validada is not None
            and not validada["informacion_suficiente"] and resultado.get("motivo_abstencion") != "fuera_de_tema"):
        try:
            revision = revisar_abstencion(MODELO_RESPUESTA, caso["pregunta"], fragmentos,
                                          categoria_modelo=buscador.categoria)
            resultado["revision_abstencion"] = revision
            if revision["puede_responder"]:
                original = deepcopy(resultado)
                candidato = generar(MODELO_RESPUESTA, {**caso, "revision_abstencion": revision},
                                    razonamiento=False, opciones={**OPCIONES, "num_predict": 768})
                if (candidato.get("respuesta_validada") is not None
                        and candidato["respuesta_validada"]["informacion_suficiente"]):
                    abstencion_original = original
                    candidato["abstencion_inicial"] = deepcopy(original)
                    candidato["revision_abstencion"] = revision
                    resultado = candidato
                    validada = candidato["respuesta_validada"]
                else:
                    resultado["reintento_abstencion"] = candidato
        except (ValueError, RuntimeError, KeyError, TypeError) as error:
            # La abstención inicial ya es válida: un fallo en esta revisión
            # opcional no autoriza una respuesta ni la sustituye por un error.
            resultado["error_revision_abstencion"] = str(error)
    if validada is not None and validada["informacion_suficiente"]:
        inicio_revision = perf_counter()
        try:
            revision = revisar_respaldo(MODELO_RESPUESTA, caso["pregunta"], validada, fragmentos,
                                       categoria_modelo=buscador.categoria,
                                       temas_consulta=temas_explicitos(caso["pregunta"]))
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
    if abstencion_original is not None and resultado.get("respuesta_validada") is None:
        abstencion_original["reintento_abstencion"] = resultado
        resultado = abstencion_original
    return {
        "pregunta": pregunta,
        "pregunta_contextualizada": caso["pregunta"],
        "version_busqueda": VERSION_BUSQUEDA,
        "version_guardia_diagnostico": VERSION_GUARDIA_DIAGNOSTICO,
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
