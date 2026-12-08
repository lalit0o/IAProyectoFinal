"""Adaptador HTTP del RAG local. Nunca publica salidas sin validar del LLM."""

import logging
import unicodedata
from threading import Lock
from urllib.parse import urlsplit

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator

from Backend.categorias import normalizar_categoria
from final_docker.ChatbotRAG.comparar_generacion import RespuestaOllamaInvalida, limite_consulta

router = APIRouter()
logger = logging.getLogger(__name__)
_lock = Lock()
_buscador = None


class PreguntaChat(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    pregunta: str = Field(min_length=1, max_length=2000)
    categoria_modelo: str

    @field_validator("pregunta")
    @classmethod
    def pregunta_valida(cls, valor: str) -> str:
        if any(unicodedata.category(c) == "Cc" and c not in ("\n", "\r", "\t") for c in valor):
            raise ValueError("La pregunta contiene caracteres de control no permitidos.")
        if not any(not (c.isspace() or unicodedata.category(c) == "Cf") for c in valor):
            raise ValueError("La pregunta no puede estar vacía.")
        return valor

    @field_validator("categoria_modelo")
    @classmethod
    def categoria_valida(cls, valor):
        return normalizar_categoria(valor)


class Fuente(BaseModel):
    fuente_id: str
    titulo: str
    institucion: str
    url: str


class Evidencia(BaseModel):
    fragmento_id: str
    cita: str


class RespuestaChat(BaseModel):
    respuesta: str
    informacion_suficiente: bool
    categoria_modelo: str
    fuentes: list[Fuente]
    evidencias: list[Evidencia]


def ejecutar_rag(pregunta, categoria):
    # Se carga solo al recibir la primera pregunta; un fallo del chat no impide
    # utilizar el clasificador. Reutilizamos el índice entre preguntas.
    global _buscador
    from final_docker.ChatbotRAG.chat_terminal import BuscadorDental, responder
    if _buscador is None:
        _buscador = BuscadorDental(solo_local=True)
    _buscador.categoria = categoria
    return responder(pregunta, _buscador)


def respuesta_publica(informe, categoria):
    resultado = informe["resultado"]
    validada = resultado.get("respuesta_validada")
    if validada is None:
        if resultado.get("verificacion_respaldo", {}).get("respaldada") is False:
            detalle = "La explicación no superó la revisión de respaldo. No se muestra para evitar afirmaciones sin verificar. Puedes reformular la pregunta o intentarlo de nuevo."
        elif any("No se pudo verificar el respaldo" in p for p in resultado.get("problemas_formato", [])):
            detalle = "No se pudo completar la revisión de la explicación. Inténtalo de nuevo."
        else:
            detalle = "No se pudo comprobar el formato o las citas de la explicación. Inténtalo de nuevo."
        raise HTTPException(502, detalle)
    from final_docker.ChatbotRAG.comparar_generacion import RESPUESTA_INSUFICIENTE, RESPUESTA_DIAGNOSTICO_PERSONAL, RESPUESTA_DECISION_INDIVIDUAL, RESPUESTA_FUERA_DE_TEMA, validar_respuesta
    fragmentos = informe["fragmentos"]
    if validar_respuesta(validada, fragmentos):
        raise HTTPException(502, "No se pudo verificar la explicación. Intenta con otra pregunta.")
    fuentes = []
    evidencias = []
    if validada["informacion_suficiente"]:
        if resultado.get("verificacion_respaldo", {}).get("respaldada") is not True:
            raise HTTPException(502, "No se pudo verificar la explicación. Intenta con otra pregunta.")
        por_id = {f["id"]: f for f in fragmentos}
        for evidencia in validada["evidencias"]:
            f = por_id[evidencia["fragmento_id"]]
            url = urlsplit(f["url"])
            if url.scheme not in ("http", "https") or not url.netloc:
                raise HTTPException(502, "No se pudo verificar la referencia de la explicación.")
            evidencias.append(Evidencia(**evidencia))
            if not any(s.url == f["url"] for s in fuentes):
                fuentes.append(Fuente(fuente_id=f["fuente_id"], titulo=f["titulo"],
                                      institucion=f["institucion"], url=f["url"]))
    abstencion = (RESPUESTA_DIAGNOSTICO_PERSONAL if resultado.get("motivo_abstencion") == "diagnostico_personal"
                  else RESPUESTA_DECISION_INDIVIDUAL if resultado.get("motivo_abstencion") == "solicitud_explicita_de_decision_individual"
                  else RESPUESTA_FUERA_DE_TEMA if resultado.get("motivo_abstencion") == "fuera_de_tema"
                  else RESPUESTA_INSUFICIENTE)
    return RespuestaChat(
        respuesta=validada["respuesta"] if validada["informacion_suficiente"] else abstencion,
        informacion_suficiente=validada["informacion_suficiente"], categoria_modelo=categoria,
        fuentes=fuentes, evidencias=evidencias,
    )


@router.post("/chat/", response_model=RespuestaChat)
@limite_consulta(segundos=600)
def chat(peticion: PreguntaChat):
    # La categoría del buscador es mutable. Mantener el bloqueo hasta terminar
    # evita mezclar categorías y saturar el modelo local con varias peticiones.
    if not _lock.acquire(blocking=False):
        raise HTTPException(429, "El chat está respondiendo otra pregunta. Intenta de nuevo en un momento.")
    try:
        try:
            informe = ejecutar_rag(peticion.pregunta, peticion.categoria_modelo)
        except ValueError:
            logger.exception("Pregunta o corpus no procesable")
            raise HTTPException(422, "No se pudo procesar la pregunta. Intenta escribirla de forma más breve.")
        return respuesta_publica(informe, peticion.categoria_modelo)
    except HTTPException:
        raise
    except TimeoutError:
        raise HTTPException(504, "La respuesta tardó demasiado. Intenta de nuevo en un momento.")
    except RespuestaOllamaInvalida:
        logger.exception("Respuesta inválida de Ollama")
        raise HTTPException(502, "El chat recibió una respuesta inválida del modelo local. Intenta de nuevo.")
    except (ImportError, OSError, RuntimeError):
        logger.exception("RAG local no disponible")
        raise HTTPException(503, "El chat no está disponible. Comprueba que Ollama y los modelos locales estén preparados.")
    except Exception:
        logger.exception("Error en el RAG")
        raise HTTPException(502, "No se pudo obtener una respuesta verificada. Intenta de nuevo.")
    finally:
        _lock.release()
