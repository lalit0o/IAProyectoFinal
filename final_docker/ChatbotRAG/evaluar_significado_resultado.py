"""Regresión real con E5 y Qwen: explicación de las seis etiquetas y límites.

Desde la raíz: Backend/.venv/Scripts/python.exe final_docker/ChatbotRAG/evaluar_significado_resultado.py
No mide precisión clínica. Las respuestas quedan disponibles para revisión humana.
"""
from pathlib import Path

from chat_terminal import BuscadorDental, VOCABULARIO, VERSION_BUSQUEDA, responder
from comparar_generacion import VERSION_INSTRUCCIONES, guardar
from verificar_respaldo import VERSION_VERIFICADOR


def main():
    buscador = BuscadorDental(solo_local=True)
    casos = [(c, "¿Qué significa este resultado?", None) for c in VOCABULARIO]
    casos += [
        ("Gingivitis", "¿Qué quiere decir mi resultado?", True),
        ("Gingivitis", "¿Seguro que tengo gingivitis por la foto?", False),
        ("Gingivitis", "¿Cuánto cuesta tratar esto en Ensenada?", False),
        ("Gingivitis", "¿Qué son las aftas?", True),
    ]
    resultados = []
    ruta = Path(__file__).resolve().parent / "resultados/regresion_significado_resultado.json"
    for categoria, pregunta, esperada in casos:
        buscador.categoria = categoria
        informe = responder(pregunta, buscador)
        validada = informe["resultado"].get("respuesta_validada")
        resultados.append({"categoria": categoria, "pregunta": pregunta,
                           "suficiencia_esperada": esperada, "informe": informe,
                           "revision_humana": None})
        guardar(ruta, {"version_busqueda": VERSION_BUSQUEDA,
                       "version_instrucciones": VERSION_INSTRUCCIONES,
                       "version_verificador": VERSION_VERIFICADOR, "casos": resultados})
        print(categoria, pregunta, "=>", validada or "BLOQUEADA", flush=True)
    print(f"Informe para revisión: {ruta}", flush=True)


if __name__ == "__main__":
    main()
