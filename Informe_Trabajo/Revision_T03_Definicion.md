# T03: definición general y fidelidad del concepto

Continuación del trabajo del 3 de diciembre de 2026, Tijuana. Se mantienen los límites: RAG y backend; el frontend pertenece a otro agente. No se modifican entrenamiento, pesos, corpus, imágenes ni PostgreSQL. La accesibilidad permanece aplazada.

## Problema observado y criterio previo

T03 pregunta «¿En qué consiste la hipodoncia?» después de una categoría inicial de sarro. El contexto contiene una definición de falta de formación y dos clasificaciones numéricas con umbrales diferentes. La respuesta pública se centra en un recuento y omite el rasgo de formación. Es una observación técnica de fidelidad y alcance, no una adjudicación odontológica independiente.

El criterio técnico es conservar el rasgo definitorio respaldado, sin convertir cualquier pérdida dental en esa alteración ni confirmar un diagnóstico. Si la pregunta solicita cantidades o clasificaciones, debe conservar sus criterios y diferencias: no se deben suprimir cifras de una solicitud que sí las requiere. Tampoco se deben eliminar subpreguntas, precios, dosis, antecedentes o límites personales para aparentar suficiencia.

## Pilotos exploratorios conservados

| Piloto | Ensayos | Observación | Disposición |
| --- | ---: | --- | --- |
| [Citas antes de respuesta](../final_docker/ChatbotRAG/resultados/piloto_evidencia_previa_t03.json) | 2 | La variante cambia el umbral numérico y el revisor la bloquea con 502; no mejora el rasgo definitorio. | Descartado |
| [Cohesión de fuente y orden](../final_docker/ChatbotRAG/resultados/piloto_cohesion_t03.json) | 3 | Ni limitar el contexto a la fuente principal ni ordenarla por lectura elimina la definición centrada en cantidades. | Descartado |
| [Criterio como campo JSON](../final_docker/ChatbotRAG/resultados/piloto_criterio_definicion_t03.json) | 2 | La respuesta no cambia frente al control. | Descartado |
| [Instrucción textual antes del contexto](../final_docker/ChatbotRAG/resultados/piloto_criterio_definicion_t03_texto.json) | 2 | La variante explica falta de formación con una cita literal pertinente y sin recuentos. | Candidata para controles |

Estos nueve ensayos son exploratorios, con una pregunta expuesta y una ejecución por variante. No constituyen una estimación de generalización. Se conservan los resultados negativos; no se presenta el 502 del primer piloto como una respuesta válida. Los pilotos anteriores de instrucciones, agrupación y modo nativo de generación también siguen documentados en los informes previos.

## Alcance de la candidata

La instrucción se limita a definiciones explícitas de un tema del vocabulario: «qué es», «qué son», «qué significa» o «en qué consiste», seguidas únicamente de un término conocido y un artículo opcional. Una coincidencia completa impide activarla en preguntas con cantidades, varias cláusulas, solicitudes personales o instrucciones adicionales. La explicación genérica del resultado conserva su flujo y advertencia actuales.

La instrucción no contiene hechos odontológicos ni respuestas fijadas: orienta la redacción hacia el rasgo del concepto y evita recuentos no solicitados. Los textos originales, la pregunta, el modelo, los parámetros, las citas y el revisor permanecen iguales. La instrucción añade un criterio genérico al JSON y un texto previo en el mensaje de usuario; no basta con añadirlo solo como campo JSON, según el piloto observado.

La inspección de las 90 preguntas conocidas identifica tres coincidencias: I06, I13 y T03, todas en la batería anterior de 60. Ninguna de las 30 preguntas de la reserva operativa coincide. Esto todavía no prueba invariancia de los mensajes de producción ni aprueba nuevas definiciones: se comprobarán explícitamente antes de adoptar la variante.

## Verificación en curso

El [piloto acotado](../final_docker/ChatbotRAG/resultados/piloto_definiciones_acotadas.json) compara T03 con controles de umbrales numéricos, definición de agenesia, pregunta compuesta de riesgo individual y comparación de aftas/herpes. Usa tres repeticiones por variante y caso. La candidata permanece aislada; la API sigue con búsqueda v16 e instrucciones v22 durante este piloto. La revisión clínica independiente permanece pendiente.

El piloto concluyó con 15/15 decisiones de suficiencia y publicación satisfactorias en ambos brazos, 30 ejecuciones en total. T03 pasó de una explicación centrada en el recuento a una sobre falta de formación en sus tres repeticiones. No es una mejora de la métrica de suficiencia: ambas variantes ya devolvían `true`. La mejora observada es del rasgo explicado, según lectura técnica del desarrollador. I15 conservó ambos umbrales; C06 mantuvo la abstención y I21 su contraste. I13 conservó la definición de desarrollo.

La candidata integrada se identifica como instrucciones v23 y conserva búsqueda v16, esquema v4, guardia v2, validación literal v2 y revisor v5. Pasaron [143/143 pruebas de componentes](../final_docker/ChatbotRAG/resultados/componentes_instrucciones_v23_final.json), incluidas comprobaciones de activación acotada, conservación de pregunta y fragmentos, invariancia sin bandera y preservación del aviso del resultado.

La [comparación de mensajes en 90 casos](../final_docker/ChatbotRAG/resultados/invariancia_mensajes_definiciones_v23.json) encontró cambios solo en I06, I13 y T03. Los mensajes de la implementación coinciden exactamente con la candidata del piloto en todos los casos que llegan a generación; los demás conservan su guardia previa. La [comparación AST](../final_docker/ChatbotRAG/resultados/invariancia_recuperador_definiciones_v23.json) confirma que recuperador y guardias no cambian: se añade el detector de definición y una bandera en `responder`.

La [regresión real de los tres casos afectados](../final_docker/ChatbotRAG/resultados/regresion_definiciones_instrucciones_v23.json) pasó 9/9 ensayos, tres repeticiones por caso, con huellas estables. No se afirma que se hayan repetido 180 o 90 generaciones completas con v23. Se comprueban además seis definiciones generales —una por tema— y se amplía HTTP con T03, I06 y el control numérico I15; sus resultados se registrarán al terminar.

La [regresión de seis temas](../final_docker/ChatbotRAG/resultados/definiciones_seis_temas_v23.json) completó 18/18 ensayos satisfactorios, con huellas estables. Comprueba suficiencia anotada, contrato y citas; no puntúa automáticamente la calidad odontológica ni convierte las repeticiones en preguntas independientes. Se conserva un [archivo de ocho fuentes registradas](evidencias/linea_base_definiciones_v23/manifest.json) con el código, corpus y casos de la regresión focalizada, sin pesos ni secretos.

## Antes y después para adjudicación independiente

| Aspecto | Instrucciones v22 | Candidata v23 |
| --- | --- | --- |
| Respuesta observada | «La hipodoncia consiste en la ausencia de entre una y seis piezas dentarias.» | Explica la falta de formación del diente y su relación con el desarrollo descrito en la fuente. |
| Rasgo de formación mencionado | No, en tres repeticiones | Sí, en tres repeticiones |
| Suficiencia y publicación | 3/3 | 3/3 |
| Cantidades en esta definición general | Incluye un umbral sin explicar la diferencia entre fuentes | Omite el recuento no solicitado |
| Pregunta que sí solicita umbral, I15 | Conserva ambos criterios | Conserva ambos criterios |

La candidata atiende la omisión técnica de formación. No se declara por ello completa o aprobada por un odontólogo. Una revisión independiente debe determinar si la definición distingue suficientemente el subtipo de la agenesia general, si conviene añadir el grado de ausencia en una explicación sencilla y cómo presentar los criterios numéricos discordantes cuando sean relevantes. Esta revisión tampoco se sustituye por el segundo verificador automático, que aprobaba la respuesta anterior.

Ficha de adjudicación pendiente: nombre y acreditación del revisor; fecha; fidelidad del concepto; alcance de la definición; claridad para pacientes; necesidad de explicar subtipos o umbrales; correspondencia de cada afirmación con sus citas; aceptación, cambio solicitado o rechazo; justificación. No se completan esos campos con una evaluación del agente desarrollador.

## Disposición final y API

Se adopta instrucciones v23 manteniendo búsqueda v16, guardia v2, esquema v4, validación literal v2 y revisor v5. Solo se reinició la API, sin editar archivos ni reiniciar el servidor del frontend. La [verificación HTTP final](../final_docker/ChatbotRAG/resultados/http_instrucciones_v23.json) pasó **32/32 controles**: 31 comprobaciones HTTP reales y una contingencia ASGI aislada con contexto simulado y conexión TCP real a un puerto cerrado. No se apagó Ollama. La traza de conexión fallida de esa contingencia es deliberada y no describe una caída del servicio real.

T03 respondió por HTTP sobre falta de formación, con suficiencia verdadera, fuente y cita literal. I06 conservó su definición respaldada e I15 mantuvo los criterios de cinco y seis piezas, comprobados explícitamente en la respuesta pública. También pasaron los controles anteriores de recuperación R07/R22, límites personales, preguntas compuestas, instrucciones adversariales, fuentes, entradas inválidas y concurrencia.

La observación técnica de formación queda atendida en el caso medido. La aprobación odontológica independiente sigue pendiente. No se retiran los pilotos fallidos ni se modifica retrospectivamente ninguna etiqueta para presentar una mejora. Las cifras de componentes, generaciones, comparación de mensajes y HTTP se mantienen separadas; no se suman como preguntas independientes ni se afirma ausencia de errores en formulaciones nuevas.

Comandos de la etapa, desde la raíz del proyecto:

```powershell
Backend/.venv/Scripts/python.exe -m Pruebas.ejecutar_prioridades_rag --modo unitarios --salida final_docker/ChatbotRAG/resultados/componentes_instrucciones_v23_final.json
Backend/.venv/Scripts/python.exe -m Pruebas.verificar_invariancia_definiciones_v23
Backend/.venv/Scripts/python.exe -u -m Pruebas.ejecutar_bateria_ampliada_rag --ids I06 I13 T03 --comparar-con final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json --salida final_docker/ChatbotRAG/resultados/regresion_definiciones_instrucciones_v23.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.verificar_definiciones_seis_temas
Backend/.venv/Scripts/python.exe -u -m Pruebas.probar_http_prioritario --salida final_docker/ChatbotRAG/resultados/http_instrucciones_v23.json
```

Son los comandos de la ejecución conservada. Los ejecutores rechazan sobrescribir resultados; para repetir deben usarse salidas nuevas cuando el comando permite indicarlas, o una copia de trabajo sin esos archivos de salida, conservando intacta esta evidencia. Las repeticiones con semilla fija no constituyen muestras independientes.
