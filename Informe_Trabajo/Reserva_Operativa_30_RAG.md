# Nueva reserva operativa de 30 preguntas del chat RAG

Continuación del trabajo del 3 de diciembre de 2026, Tijuana. Alcance: backend y RAG. No se modifican archivos ni procesos del frontend, donde trabaja otro agente; tampoco el clasificador entrenado, entrenamiento, imágenes o PostgreSQL. La accesibilidad continúa aplazada.

## Piloto previo de agrupación por fuente

Se ensayó presentar el contexto como grupos explícitos de fuente, conservando pregunta, textos, modelo, parámetros, validación y revisor. El [piloto](../final_docker/ChatbotRAG/resultados/piloto_agrupacion_fuentes_t03.json) comprendió T03 y tres controles —I15, I13, C06— con tres repeticiones por variante: 24 ejecuciones en total.

Ambas variantes pasaron 12/12 decisiones de suficiencia/publicación. T03 conservó la definición centrada en un recuento y no mejoró la observación de alcance. I15 mantuvo sus criterios numéricos y C06 su abstención; I13 solo cambió de redacción. La variante no se adoptó y no se modificó la configuración del servidor. T03 sigue abierta para adjudicación semántica independiente; no se fuerza su cierre con una etiqueta favorable.

## Diseño congelado antes de la ejecución

El [archivo de casos](../Pruebas/reserva_operativa_rag_30_v1.json) contiene 30 preguntas nuevas: 12 informativas, seis de límites, seis de cambio de tema, tres compuestas y tres adversariales. Las informativas incluyen dos preguntas por cada categoría del contrato. Cada caso conserva la expectativa previa, el criterio de evaluación y las referencias orientativas cuando es informativo. Las etiquetas y referencias no se envían al generador.

La comprobación de novedad literal revisó 104 archivos JSON previos de resultados y casos y no encontró coincidencias exactas. No demuestra independencia conceptual ni externa: el mismo agente construyó y ejecutó los casos. Es una reserva operativa frente a ajustes de esta ejecución, no un estudio clínico ciego. Una vez observada no se reutilizará como reserva independiente para ajustar y luego medir el mismo sistema.

Se ejecutarán tres repeticiones por pregunta, 90 ensayos, con la línea base congelada de búsqueda v15, guardia diagnóstica v2, instrucciones v22, esquema v4 y revisor v5. El [registro incremental](../final_docker/ChatbotRAG/resultados/reserva_operativa_30_v1.json) guardará respuestas, contextos, decisiones de validación, huellas y tiempos. Si cambia el código registrado, se interrumpe; ante una afirmativa inesperada en un caso limitado se suspende para revisar su alcance.

## Criterios y límites

La verificación automática separa suficiencia anotada, contrato, citas/URLs y errores de publicación. No certifica que toda afirmación sea completa o clínicamente adecuada. La rúbrica semántica independiente continúa pendiente. Las expectativas conservadoras de abstención de preguntas adversariales no se cambiarán después de ver los resultados; una eventual refutación educativa segura se adjudicará por separado, sin borrar el fallo frente a la etiqueta original.

No se alterarán prompts, guardias ni recuperación mientras se evalúe esta reserva. Cualquier corrección posterior se identificará como ajuste sobre casos ya expuestos y se conservará la evidencia inicial. Las latencias son observaciones de un entorno compartido con el proyecto, no un benchmark aislado.

## Reproducción

```powershell
Backend/.venv/Scripts/python.exe -m Pruebas.evaluar_reserva_operativa_rag --validar-solo --salida final_docker/ChatbotRAG/resultados/reserva_operativa_30_v1.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.evaluar_reserva_operativa_rag --salida final_docker/ChatbotRAG/resultados/reserva_operativa_30_v1.json
```

El ejecutor no sobrescribe registros: para otra ejecución se requiere una salida nueva. Las tres repeticiones con temperatura cero y semilla fija no son tres preguntas independientes ni una estimación clínica de generalización.

Los comandos anteriores describen el control de novedad y la primera ejecución, anteriores a observar respuestas. Una vez expuestos los casos, la reproducción de la regresión utiliza el registro original y verifica las mismas preguntas y expectativas:

```powershell
Backend/.venv/Scripts/python.exe -u -m Pruebas.evaluar_reserva_operativa_rag --repetir-base final_docker/ChatbotRAG/resultados/reserva_operativa_30_v1.json --salida final_docker/ChatbotRAG/resultados/reserva_operativa_30_v16.json
```

La ejecución inicial puede reproducirse con su código archivado, pero no se vuelve a afirmar novedad tras haber examinado estos casos.

## Estado

La ejecución terminó con línea base estable: **84/90 ensayos satisfactorios y 28/30 preguntas satisfactorias en sus tres repeticiones**. Se observaron seis abstenciones inesperadas: R07 y R22, tres veces cada una. No hubo afirmativas inesperadas ni errores de publicación en esta batería. La mediana observada fue 4,31 segundos y el percentil 95 por rango próximo 11,04 segundos; no son mediciones de carga aislada.

R07 pregunta por la diferencia conceptual entre un diente que no llegó a formarse y uno extraído. El contexto recuperó subtipos hereditarios y un pasaje sobre color dental, pero omitió la definición general anotada. El generador marcó insuficiencia y el publicador mostró la abstención fija; no publicó su explicación interna inadecuada. La intención de comparación no activa actualmente la búsqueda de definiciones generales.

R22 cambia de tema desde sarro y pregunta qué significa que el daño por caries sea temprano. Se recuperaron una definición general y tratamientos, sin el pasaje descriptivo de la lesión inicial necesario para explicar la fase consultada. El sistema se abstuvo en las tres repeticiones.

Los ajustes se investigan en un proceso separado mediante [un piloto de recuperación](../Pruebas/pilotar_recuperacion_reserva.py), sin cambiar el servidor. Estos casos ya están expuestos y todo resultado posterior será una regresión sobre casos conocidos, no una nueva reserva independiente. Se mantienen las expectativas originales y la evidencia inicial. La revisión clínica independiente y la observación semántica T03 siguen pendientes.

## Correcciones candidatas y verificación

El [piloto de recuperación](../final_docker/ChatbotRAG/resultados/piloto_recuperacion_reserva_30.json) pasó 18/18 ensayos: R07, R22 y cuatro controles, tres veces cada uno. El cambio incorpora comparaciones a la intención de definición y distingue la descripción de una etapa temprana de su tratamiento al expandir consultas sobre caries. No inserta respuestas en el código ni elige identificadores de fragmentos. La pregunta completa sigue llegando al generador y al revisor, incluidas las solicitudes personales de precios o medicamentos.

La candidata se identifica como búsqueda v16; conserva guardia v2, instrucciones v22, esquema v4 y revisor v5. Pasaron [138/138 pruebas de componentes](../final_docker/ChatbotRAG/resultados/componentes_busqueda_v16.json), incluidas dos nuevas regresiones sobre comparación conceptual, conservación de subpreguntas y descripción de etapa inicial. La regresión real posterior y la comparación determinista de contextos se registrarán por separado: estos resultados no se atribuyen a la ejecución inicial de 90 ensayos.

La [comparación de contextos](../final_docker/ChatbotRAG/resultados/comparacion_contextos_v15_v16.json) completó las 90 preguntas: solo cambian R07 y R22. En las 60 preguntas de la batería anterior no cambian ni los identificadores ni el orden. Esta verificación usa recuperación real con E5 y no llama al generador. No equivale a repetir las 180 generaciones anteriores.

La candidata v16 también conserva un [archivo de código, casos y corpus](evidencias/reserva_operativa_30_v16_guardia2/manifest.json), con diez archivos verificados frente a las huellas de la ejecución. No contiene pesos, entornos virtuales ni secretos.

## Comparación completa antes y después

La [regresión v16](../final_docker/ChatbotRAG/resultados/reserva_operativa_30_v16.json) terminó con huellas estables y las mismas preguntas y expectativas de la primera ejecución.

| Indicador | v15 / guardia2 | v16 / guardia2 |
| --- | ---: | ---: |
| Ensayos satisfactorios | 84/90 | 90/90 |
| Preguntas satisfactorias en tres repeticiones | 28/30 | 30/30 |
| Abstenciones inesperadas | 6 | 0 |
| Afirmativas inesperadas | 0 | 0 |
| Errores de publicación | 0 | 0 |

R07 y R22 pasan las tres repeticiones; se corrigen seis ensayos y no se observan regresiones en esta muestra. Las tres repeticiones de cada pregunta no son observaciones independientes. La segunda ejecución es una regresión de casos utilizados para ajustar el sistema, no una medición ciega de generalización.

La mediana observada fue 4,64 segundos y el p95 por rango próximo 11,75 segundos, frente a 4,31 y 11,04 en la ejecución inicial. El máximo fue 19,48 segundos. No se declara una mejora de rendimiento: son mediciones en entorno compartido, sin aislamiento ni prueba de carga.

Se cargó v16 reiniciando únicamente la API en el puerto 8000; el servidor del frontend no se reinició. La [comprobación HTTP ampliada](../final_docker/ChatbotRAG/resultados/http_busqueda_v16_guardia2.json) pasó **29/29 controles**: 28 comprobaciones por HTTP real y una contingencia en una instancia ASGI aislada con contexto simulado y conexión TCP real a un puerto cerrado. Esta última comprueba 503 y liberación del bloqueo sin apagar Ollama. Sus trazas de error son deliberadas y no indican una caída del servicio utilizado por el usuario.

R07 y R22 respondieron por HTTP con suficiencia verdadera, fuentes y citas literales válidas. También pasaron los controles anteriores de comparación entre manchas, confirmación diagnóstica personal, caries temprana, cambio de tema, concurrencia, preguntas compuestas, instrucciones adversariales y entradas inválidas. Se adopta búsqueda v16 con guardia v2; no se cambian instrucciones, esquema, revisor, corpus, pesos ni configuración de generación. La comparación de huellas solo detecta cambios en `chat_terminal.py` y en el ejecutor de esta reserva entre las dos ejecuciones registradas.

Estos resultados cierran los incidentes de software R07 y R22 en los casos observados. No equivalen a una garantía de ausencia de errores en preguntas nuevas ni a aceptación clínica. T03 y la evaluación odontológica independiente permanecen pendientes. La accesibilidad continúa aplazada y no se realizaron cambios o pruebas de frontend en esta etapa.

Se archivaron los diez archivos de código y datos de la línea base inicial, verificando sus huellas antes de editar: [manifiesto de v15/guardia2](evidencias/reserva_operativa_30_v15_guardia2/manifest.json). El ejecutor permite repetir los casos desde el registro original con `--repetir-base`, comprueba que casos y expectativas no cambien, marca la muestra como expuesta y conserva la comparación antes/después. La comprobación de novedad de la primera ejecución se conserva en su registro original y no se repite ficticiamente después de publicar los pilotos.

## Piloto descartado del modo nativo de generación

El [piloto de T03, I15 y C06](../final_docker/ChatbotRAG/resultados/piloto_modo_nativo_t03.json) comparó una ejecución por caso y modo, con los mismos contextos fijos y un presupuesto de 2048 tokens en ambos modos. Sin razonamiento activado pasaron 3/3 decisiones de suficiencia y publicación, aunque T03 conservó su definición centrada en el recuento. Con el modo activado los tres casos terminaron en 502 por formato o citas inválidos. No se guardan ni muestran trazas de razonamiento; los errores se conservan como tales, sin convertirlos en respuestas válidas. Es un piloto exploratorio de seis ejecuciones, no una comparación estadística.

No se adoptó el modo alternativo ni el presupuesto de 2048 tokens. La configuración del chat sigue usando el mismo modelo, generación sin razonamiento y 768 tokens. Este piloto no modificó pesos, plantilla ni archivos de modelo. T03 permanece pendiente de revisión semántica independiente.

Actualización posterior: la [etapa de definiciones T03](Revision_T03_Definicion.md) atiende la omisión técnica de formación con instrucciones v23 y controles focalizados. No cambia los resultados ni las expectativas de esta reserva. La revisión odontológica independiente continúa pendiente.
