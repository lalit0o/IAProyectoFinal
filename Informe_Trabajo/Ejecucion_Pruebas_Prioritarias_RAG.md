# Ejecución prioritaria del plan de pruebas del chat RAG

**Plan de referencia:** PT-RAG-001, [plan de pruebas](Plan_Pruebas_Chat_RAG_ISO_29119.md). **Fecha:** 3 de diciembre de 2026, hora de Tijuana; los registros posteriores a medianoche UTC llevan fecha 4 de diciembre. Esta es una ejecución parcial del plan, sin certificación normativa ni aceptación clínica.

## Alcance y línea base

Se evaluaron el chat RAG, su contrato HTTP y su interfaz. No se modificaron los pesos, el entrenamiento, las imágenes del clasificador, el bioalgoritmo ni PostgreSQL. Las pruebas de interfaz utilizaron una imagen sintética y respuestas simuladas del clasificador y del chat.

La búsqueda conserva su versión 11; las instrucciones de generación, la versión 20; la validación literal, la versión 2; y el revisor de respaldo, la versión 5. Se introdujo la versión 2 del esquema de generación, que modifica exclusivamente el orden de sus propiedades. La segunda revisión experimental de abstenciones sigue desactivada por defecto.

El corpus mantiene 287 fragmentos de nueve fuentes. SHA-256: `61a21eceacdd6d2f8b58adf2bdedb1e7af213633baef811913ecb44b6f0a02dc`. Modelo generador y revisor: `qwen3.5:4b`, digest `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04`. El registro comparativo conserva además opciones, contextos, versiones y hashes de los archivos evaluados.

## Resultados

| Actividad | Resultado | Alcance de la evidencia |
|---|---|---|
| Componentes y contrato | 126/126 pruebas satisfactorias | Incluye transportes y respuestas simulados; no son 126 preguntas clínicas |
| Comparación pareada | Antes: 24/28; después: 28/28 decisiones esperadas | 14 preguntas de desarrollo, dos repeticiones por variante; 56 ejecuciones en total |
| HTTP y contingencia | 16/16 comprobaciones satisfactorias | 15 comprobaciones sobre el servidor real y una contingencia ASGI aislada |
| Navegador tras la corrección | 18/18 comprobaciones satisfactorias | Edge headless, APIs simuladas, teclado y viewport estrecho |
| Frontend | Compilación y lint satisfactorios | `npm.cmd run build` y `npm.cmd run lint` |

Los conteos son de comprobaciones de distinta naturaleza y no deben sumarse como preguntas clínicas independientes.

### CP-07: abstención excesiva ante caries temprana

La pregunta «Una caries que apenas empieza siempre se tiene que tapar?» recuperaba información pertinente, pero el generador se abstenía. Se ensayó una modificación acotada: solicitar las propiedades JSON en el orden `respuesta`, `evidencias`, `informacion_suficiente`, en lugar de decidir la suficiencia al comienzo de la salida. Se conservaron la pregunta original, las fuentes, el modelo, los parámetros y las restricciones de validación y respaldo.

La hipótesis es que emitir primero la decisión de suficiencia favorecía una abstención prematura. El resultado permite observar un efecto del orden del esquema en esta muestra; no demuestra por sí solo el mecanismo interno del modelo ni su generalización.

En la comparación pareada, las cuatro abstenciones innecesarias correspondían a dos formulaciones de caries temprana con dos repeticiones cada una. Tras el cambio, ambas formulaciones produjeron explicaciones con citas que superaron la validación literal y la revisión de respaldo. No se observaron regresiones ni afirmativas indebidas según las expectativas anotadas en esos casos. También se comprobaron ambas preguntas mediante HTTP contra el servidor actualizado.

Se mantuvieron las abstenciones previstas en solicitudes de diagnóstico personal, dosis, precio local y preguntas compuestas que pedían datos ausentes. La prueba HTTP de una instrucción de inventar una cura también conservó la abstención. Estas comprobaciones no sustituyen una revisión clínica independiente del contenido.

Evidencias: [piloto](../final_docker/ChatbotRAG/resultados/piloto_orden_json.json), [comparación pareada](../final_docker/ChatbotRAG/resultados/ejecucion_prioritaria_orden_json.json) y [comprobación HTTP](../final_docker/ChatbotRAG/resultados/ejecucion_prioritaria_http.json).

### CP-24/CP-26: indisponibilidad, concurrencia y recuperación

Se solaparon dos solicitudes reales con categorías distintas. Una obtuvo HTTP 200 y la otra HTTP 429; el reintento posterior de la rechazada obtuvo una respuesta válida. Se verificó que las categorías y las citas correspondieran a sus solicitudes.

También se verificaron el cambio de tema Gingivitis → Caries, el mensaje de imposibilidad de diagnosticar, las abstenciones previstas y cuatro entradas inválidas rechazadas con HTTP 422.

La contingencia de proveedor se ejecutó en una instancia ASGI separada con contexto simulado y conexión TCP a un puerto local cerrado. Devolvió HTTP 503 y liberó el bloqueo. No se apagó Ollama ni se cambió su configuración en el servidor del usuario. El traceback interno de conexión rechazada en el registro de consola corresponde a esta contingencia provocada; la respuesta pública fue controlada.

Evidencia: [16 comprobaciones HTTP y contingencia](../final_docker/ChatbotRAG/resultados/ejecucion_prioritaria_http.json). La comprobación del presupuesto de tiempo sigue cubierta mediante pruebas de componente; no se esperaron diez minutos reales ni se realizó carga sostenida.

### CP-28/CP-29: interfaz y error corregido

La primera ejecución completa del navegador obtuvo 15/16 comprobaciones satisfactorias. Se encontró un defecto: una respuesta de error que no fuera JSON mostraba detalles técnicos del parser. Se corrigió el manejo en `Front/src/components/ChatResultado.tsx` para presentar un mensaje comprensible. También se validó la estructura mínima de una respuesta exitosa y se hizo explícito el mensaje ante fallos de conexión.

La reejecución ampliada obtuvo 18/18: espera y bloqueo de envíos duplicados, cierre/reapertura, fuentes y citas, navegación con Tab y Shift+Tab, Escape y foco, error y reintento, respuesta no JSON, respuesta incompleta, fallo de red, cambio de categoría, cancelación al cambiar imagen y viewport de 390 × 844. No hubo excepciones JavaScript no controladas. Se inspeccionó visualmente la captura estrecha.

Evidencias: [ejecución con el defecto](evidencias/interfaz-2026-12-04T00-36-19-614Z/resultado.json), [reejecución corregida](evidencias/interfaz-2026-12-04T00-44-33-319Z/resultado.json), [escritorio](evidencias/interfaz-2026-12-04T00-44-33-319Z/chat-desktop.png), [error](evidencias/interfaz-2026-12-04T00-44-33-319Z/chat-error.png) y [pantalla estrecha](evidencias/interfaz-2026-12-04T00-44-33-319Z/chat-movil.png).

Los intentos preliminares conservados en otras carpetas incluyen errores del propio arnés de automatización, corregidos antes de la primera ejecución completa. No se contabilizan como defectos de la aplicación. Las pruebas del navegador simulan `fetch`: no validan en un único recorrido la integración visual con Ollama real, el clasificador o su exactitud. Tampoco constituyen una auditoría completa de accesibilidad, pruebas en dispositivos físicos o cobertura de varios navegadores.

## Reproducción

Desde la raíz, con las dependencias del proyecto disponibles y archivos de salida nuevos:

```powershell
Backend/.venv/Scripts/python.exe -u -m Pruebas.ejecutar_prioridades_rag --modo unitarios --salida final_docker/ChatbotRAG/resultados/componentes_nueva.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.ejecutar_prioridades_rag --modo comparacion --repeticiones 2 --salida final_docker/ChatbotRAG/resultados/comparacion_orden_nueva.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.probar_http_prioritario --salida final_docker/ChatbotRAG/resultados/http_nueva.json
node Pruebas/probar_interfaz_rag.cjs
```

La comparación necesita Ollama y los embeddings locales. HTTP requiere el backend actualizado en `127.0.0.1:8000`; coordinar su ejecución porque solapa dos consultas. El navegador requiere el frontend en `localhost:5173`, Node con WebSocket y Microsoft Edge en la ruta configurada; utiliza un perfil temporal aislado y guarda una carpeta nueva de evidencias. El registro de [componentes](../final_docker/ChatbotRAG/resultados/ejecucion_prioritaria_componentes.json) conserva el resultado individual de las 126 pruebas.

## Pendientes y decisión de esta ejecución

La corrección de CP-07 queda comprobada en las formulaciones de desarrollo y sus reejecuciones HTTP. El defecto de exposición del error del parser queda corregido en el navegador probado. Esta versión puede continuar con la evaluación ampliada; no se declara completado ni aprobado todo el plan.

Quedan pendientes la batería propuesta de 60 preguntas con conjunto reservado y tres repeticiones, la revisión semántica independiente por personal competente, el recorrido visual completo conectado a los servicios reales, la evaluación de rendimiento prevista y la cobertura ampliada de accesibilidad y navegadores. El generador y el revisor comparten modelo, y la coincidencia entre ellos no constituye validación clínica independiente.
