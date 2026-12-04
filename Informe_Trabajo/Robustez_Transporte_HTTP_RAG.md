# Transporte HTTP y recuperación ante fallos del proveedor

Continuación del plan del chat RAG. Alcance: transporte y contrato del backend. No se modifican frontend, entrenamiento, pesos, corpus, imágenes ni PostgreSQL. La accesibilidad permanece aplazada.

El usuario indicó que utiliza su computadora, incluida la GPU: se le avisará antes de iniciar consultas o pruebas del agente que puedan utilizarla. Esta etapa usa un proveedor sintético local y un contexto fijo; no llama a Ollama, E5 ni al clasificador para producir respuestas. Las pruebas de componentes y el servidor de la API usan CPU. Mantener los servicios abiertos no implica que este arnés ejecute inferencia real.

## Diseño y aislamiento

El [arnés](../Pruebas/probar_transporte_aislado_rag.py) levanta un servidor HTTP en un puerto efímero de loopback y una aplicación ASGI de pruebas con el router real del chat. El buscador y las respuestas del proveedor son sintéticos. La solicitud y respuesta del proveedor atraviesan sockets HTTP reales; la entrada al router usa `TestClient`, no el servidor compartido del puerto 8000. Los parches viven únicamente en el proceso de pruebas.

Se ejercitan nueve fallos: bytes inválidos, JSON inválido y estructura incorrecta en generación; HTTP 500 del proveedor; demora real en generación y en revisión; bytes inválidos y JSON interno inválido en revisión; rechazo válido del revisor. Hay un control correcto inicial y otro después de cada fallo: **19 comprobaciones**, con diez controles correctos y nueve fallos inducidos.

Se comprueban estado HTTP, ausencia de una marca privada en la respuesta pública, liberación del bloqueo y recuperación de la siguiente petición. Un rechazo válido del revisor conserva su rechazo sin reintento; una revisión de formato incorrecto tiene solo un reintento. El presupuesto de 80 ms de los escenarios de timeout se comparte entre llamadas; la demora de 250 ms se aplica en el proveedor de pruebas. No se cambia el presupuesto de producción ni se espera a que transcurran sus 600 segundos.

## Incidente observado y corrección

La [línea base del arnés v2](../final_docker/ChatbotRAG/resultados/transporte_aislado_base_v2.json) pasó **18/19** comprobaciones. Una respuesta con UTF-8 inválido durante generación causó `UnicodeDecodeError`, que es un subtipo de `ValueError`. La API lo clasificaba como entrada no procesable y devolvía **422**, atribuyendo indebidamente el problema a la pregunta. El bloqueo sí se liberaba y la petición siguiente funcionaba.

Se añadió `UnicodeDecodeError` al tratamiento de errores de decodificación del proveedor en `comparar_generacion.api`. Ahora produce `RespuestaOllamaInvalida` y la API devuelve **502** con un mensaje de proveedor inválido. No cambia la validación de preguntas, los prompts, las citas, el recuperador ni las decisiones clínicas. Se añadió una regresión de componente que verifica la clase del error ante los mismos bytes.

La [reejecución corregida](../final_docker/ChatbotRAG/resultados/transporte_aislado_corregido_v2.json) pasó **19/19**. La [comparación](../final_docker/ChatbotRAG/resultados/comparacion_transporte_utf8.json) confirma el mismo arnés y casos en ambos lados; entre las fuentes registradas solo cambia `comparar_generacion.py`, y solo la función `api` cambia por AST. Las huellas se mantienen estables durante cada ejecución.

La [batería de componentes](../final_docker/ChatbotRAG/resultados/componentes_transporte_utf8.json) pasó **144/144**. Se conserva un [archivo de ocho fuentes registradas](evidencias/linea_base_transporte_utf8/manifest.json). La corrección se carga reiniciando únicamente la API. No se repiten generaciones reales del LLM para este cambio de clasificación de errores: la rama correcta y la recuperación se verifican en el transporte aislado y no se han modificado las funciones de mensajes o generación.

## Ajuste del arnés y conservación de evidencia

El [primer intento](../final_docker/ChatbotRAG/resultados/transporte_aislado_antes.json) se conserva, pero no se utiliza como línea base del fallo corregido. Sus bytes empezaban por un BOM y no ejercitaban el caso UTF-8 buscado; además, el estímulo de revisión tenía JSON externo roto, mientras que el contador esperado correspondía a JSON interno roto. Se corrigieron ambos estímulos antes de la comparación v2. El fallo del contador en ese primer intento era del arnés; no demuestra que producción reintentara indebidamente un rechazo.

## Cobertura y límites

La etapa amplía CP-23, CP-24 y CP-25 con transporte real controlado y recuperación tras fallos. No se presenta como un ensayo de caída del proceso real de Ollama, descarga del modelo, arranque frío del motor, carga concurrente de GPU, interfaz o calidad odontológica. Tampoco prueba que una solicitud HTTP de 600 segundos funcione en cualquier proxy: comprueba el mecanismo compartido de vencimiento con un plazo reducido y medido.

Permanecen fuera de esta etapa el recorrido de fotografía real en el frontend de otro agente y el arranque frío del motor compartido. La revisión odontológica independiente sigue pendiente. Las comprobaciones anteriores de concurrencia real y API de v23 se conservan como resultados de su versión, sin atribuir una nueva ejecución de 32 controles a este ajuste.

Para repetir, con salida nueva:

```powershell
Backend/.venv/Scripts/python.exe -u -m Pruebas.probar_transporte_aislado_rag --salida final_docker/ChatbotRAG/resultados/transporte_aislado_nuevo.json
```
