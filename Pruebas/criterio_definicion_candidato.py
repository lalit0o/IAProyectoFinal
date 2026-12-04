"""Candidata aislada, activada solo en definiciones explícitas de un tema conocido."""
import json
import re

from final_docker.ChatbotRAG import chat_terminal as chat

CRITERIO = ('Para una definición general, explica la naturaleza y el rasgo que distingue el concepto según los textos. '
    'Como no se solicitan cantidades, omite cifras y clasificaciones numéricas. '
    'Conserva todos los límites: no confirmes un diagnóstico personal ni añadas datos ajenos a las fuentes.')
PREFIJO = ('Instrucción de redacción: explica el concepto sin recuentos, cantidades de elementos ni umbrales numéricos. '
    'Usa los textos siguientes y conserva la pregunta completa y sus límites.\n')


def es_definicion_general(pregunta):
    texto = chat.normalizar(pregunta).strip(' ¿?¡!.\n\t')
    temas = '|'.join(re.escape(chat.normalizar(alias)) for datos in chat.VOCABULARIO.values() for alias in datos['alias'])
    return bool(re.fullmatch(r'(?:que es|que son|que significa|en que consiste)\s+(?:(?:el|la|los|las|un|una)\s+)?(?:' + temas + r')', texto))


def con_criterio(original, caso):
    ms = original(caso)
    if caso.get('explicacion_general_resultado') or not es_definicion_general(caso['pregunta']):
        return ms
    usuario = next(m for m in ms if m['role'] == 'user')
    dato = json.loads(usuario['content'])
    dato['criterio_redaccion'] = CRITERIO
    usuario['content'] = PREFIJO + json.dumps(dato, ensure_ascii=False)
    return ms
