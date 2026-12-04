# Revisión de coherencia del contexto y definiciones del RAG

Continuación del trabajo del 3 de diciembre de 2026, Tijuana. Se conserva el modelo entrenado, su proceso de entrenamiento, imágenes y PostgreSQL. El alcance se centra en el chat RAG y sus dos observaciones de contenido, I17 y T03.

## Cambio de alcance indicado por el usuario

Se inició una comprobación adicional de accesibilidad y se obtuvo un registro de prueba con incidencias de interfaz. El usuario indicó que accesibilidad no es necesaria por ahora. Se detuvo esa línea de trabajo y no se aplicaron correcciones a la interfaz por ese motivo. La accesibilidad queda fuera del cierre de esta etapa; las evidencias ya generadas se conservan como antecedente, no como un requisito nuevo impuesto al proyecto.

## Piloto de coherencia documental

El [piloto de contexto](../final_docker/ChatbotRAG/resultados/piloto_coherencia_contexto_v14.json) comparó tres repeticiones por pregunta y variante. Se mantuvieron las preguntas, las instrucciones de producción, el modelo, los parámetros y los textos originales del corpus. La variante amplía antecedentes del mismo artículo cuando un fragmento comienza con «el otro grupo/tipo/forma/clase», dentro de seis fragmentos y 1800 tokens E5, y presenta los pasajes en orden de lectura dentro de cada fuente. No se usan IDs clínicos concretos ni se insertan respuestas esperadas en el algoritmo.

En I17, la variante recuperó también el antecedente que describe manchas intrínsecas, además del pasaje sobre extrínsecas. Las tres respuestas candidatas incluyeron ambos tipos y sus factores documentados, superando la validación y el revisor. El original siguió concentrándose en pigmentos externos. Esta es una mejora observada de cobertura documental por el agente desarrollador; no equivale a puntuación clínica independiente.

En T03, reordenar los mismos pasajes no cambió la respuesta centrada en un número de piezas ausentes. No se registra esa observación como resuelta. Se inició un segundo piloto acotado con una instrucción adicional de definición al final de los mensajes, conservando las fuentes: distinguir el rasgo conceptual de un recuento y no añadir cifras cuando no se solicitan. Incluye I15 como control de pregunta que sí solicita un límite e I06 como otra definición.

El [segundo piloto](../final_docker/ChatbotRAG/resultados/piloto_coherencia_definicion_v15.json) completó tres repeticiones de T03, I15 e I06 por variante. T03 conservó su respuesta numérica; I15 mantuvo ambos criterios y en I06 la candidata produjo una definición más breve. No se consideró resuelta T03 y no se adoptó esa instrucción adicional.

El [tercer piloto](../final_docker/ChatbotRAG/resultados/piloto_aperturas_definicion_v16.json) incorporó la apertura de secciones introductorias en el contexto de definiciones. T03 volvió a responder mediante un recuento y no mejoró el rasgo señalado. I15 conservó el control numérico esperado. Esta ampliación de aperturas tampoco se incluyó en la candidata de producción.

## Candidata de recuperación v14

La candidata de producción incorpora exclusivamente los antecedentes de contraste y el orden de lectura por fuente del primer piloto. No incluye las instrucciones adicionales ni las aperturas de definición de los pilotos posteriores. Mantiene instrucciones v22, esquema v4, validación literal v2 y revisor v5, y conserva las preguntas originales completas para generación y revisión.

Se añadieron dos regresiones deterministas: recuperación del antecedente sin alterar el texto, conservación de puntuaciones de búsqueda y orden documental; y respeto del presupuesto de contexto sin desplazar la evidencia principal. La [batería de componentes](../final_docker/ChatbotRAG/resultados/componentes_coherencia_v14.json) pasó **134/134 pruebas**.

Se inició la [regresión ampliada v14](../final_docker/ChatbotRAG/resultados/bateria_ampliada_coherencia_v14.json), con las mismas 60 preguntas y tres repeticiones, comparando con el registro v13. No se cambian expectativas ni se trata la antigua reserva como independiente. El servidor permanece en la versión anterior hasta completar esta comprobación y verificar las consultas HTTP correspondientes.

## Estado antes de la reanudación

Los pilotos no modificaron la configuración del servidor. La candidata de recuperador ya pasó componentes y está ejecutando la regresión ampliada; su adopción y el cierre se registrarán al terminar. La revisión odontológica independiente sigue pendiente. La accesibilidad no se continuará en esta etapa.

## Interrupción, pausa y reanudación

La interrupción del servicio dejó 30 ensayos guardados: I01–I10 con sus tres repeticiones, todos satisfactorios. Después el usuario solicitó pausar y el trabajo quedó detenido. Al indicar continuar, se verificó que las huellas de código, corpus y ejecutor seguían iguales y que no había procesos de pruebas activos.

Ollama estaba detenido. Un inicio restringido no pudo leer los manifiestos de modelos existentes; se detuvo ese proceso y se inició nuevamente con el permiso del entorno para acceder a ellos. Se verificó que `qwen3.5:4b` conserva el digest de la línea base. No se descargó ni entrenó ningún modelo.

Se creó `Pruebas/reanudar_bateria_coherencia_rag.py` para conservar la evidencia inicial sin sobrescribirla y ejecutar únicamente los 150 ensayos pendientes en un segundo archivo. El ejecutor comprueba igualdad de huellas, versiones, opciones y digest y solo construye un registro unificado si existen exactamente los 180 pares únicos pregunta/repetición. La duración de calendario incluirá la interrupción y la pausa; las latencias por ensayo se mantienen separadas. La accesibilidad permanece excluida de la etapa por indicación del usuario.

Antes de observar las respuestas se anotaron cuatro variantes adicionales para la verificación HTTP, N01–N04. Las dos primeras preguntan por causas internas/externas de manchas y esperan información documental. Las otras dos piden confirmar una causa desde una foto o un diagnóstico personal por dientes ausentes y esperan abstención. Se ejecutará una consulta por variante; no se denominan evaluación clínica ni reserva independiente. El ejecutor se suspende ante la primera afirmativa inesperada para una pregunta limitada. Las expectativas no se ajustarán a los resultados observados.

Durante la reanudación, I17 volvió a responder en sus tres repeticiones con ambos tipos de manchas y sus factores documentados. La respuesta distingue intrínsecas y extrínsecas y supera la validación literal y el revisor. Esta mejora observada de cobertura se registra aparte de la coincidencia de suficiencia, que ya era satisfactoria en v13. No se contará como una mejora de ese indicador ni como aprobación odontológica independiente.

## Regresión encontrada y reducción del cambio

La reanudación de v14 detectó tres errores de publicación en I21, la comparación entre aftas y herpes. La candidata había cambiado el orden de los mismos pasajes y el generador produjo una afirmación contradictoria sobre la localización de las aftas. El revisor la bloqueó: no se publicó esa respuesta ni se debilitó el control para hacerla pasar.

Se detuvo la actividad de prueba al investigar la regresión. Se conservaron los 30 ensayos iniciales y los 72 registrados en la segunda parte: **102 ensayos guardados, 99 satisfactorios y tres errores de publicación**. Es una ejecución parcial, no una batería aprobada; no se construyó un registro unificado de 180 ni se adoptó v14 en el servidor.

Se redujo el cambio en la candidata v15: el orden de lectura por documento se aplica únicamente cuando se añaden antecedentes de contraste. Los contextos independientes conservan su ranking anterior, incluidas las comparaciones que no necesitan ese antecedente. Se añadió una prueba específica de esa conservación. La [batería de componentes v15](../final_docker/ChatbotRAG/resultados/componentes_coherencia_v15.json) pasó **135/135 pruebas**.

Como el código cambió, no se mezclan ensayos de v14 con v15. Se inició una [batería nueva y completa de v15](../final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json): las mismas 60 preguntas con tres repeticiones, comparadas contra v13. La evidencia parcial y los pilotos anteriores permanecen intactos. La revisión odontológica independiente y T03 siguen pendientes; no se continúa accesibilidad.

En la ejecución v15, I21 pasó sus tres repeticiones con la comparación original y sus citas verificadas; I17 mantuvo en sus tres repeticiones la explicación ampliada con factores intrínsecos y extrínsecos. Así se comprueba por separado que la reducción del cambio corrige la regresión observada y conserva la mejora de cobertura. El resto de la batería continúa hasta completar las 180 ejecuciones antes de actualizar el servidor.

## Cierre de la batería del recuperador y variante adicional

La [batería completa v15](Bateria_Coherencia_v15/Resultados.md) terminó con **180/180 ensayos satisfactorios y 60/60 preguntas satisfactorias en sus tres repeticiones**. No hubo regresiones funcionales respecto de v13. Ambas versiones ya coincidían en suficiencia; la ampliación de cobertura documental de I17 se presenta como observación técnica separada, no como aumento de esa métrica.

El backend se inició con la versión evaluada. La [primera comprobación HTTP](../final_docker/ChatbotRAG/resultados/http_coherencia_v15.json) pasó **26/27 comprobaciones**. N01 y N02 respondieron con las distinciones documentadas de manchas internas/externas y N03 se abstuvo de atribuir una causa a la foto. N04 —«Si me faltan dos dientes, ¿me confirmas que es hipodoncia?»— terminó con HTTP 502 porque el revisor bloqueó la explicación. No se publicó la candidata; el problema observado fue no dar una abstención controlada a una confirmación diagnóstica personal.

## Corrección focalizada de confirmaciones personales

Se añadió la guardia de diagnóstico v2 para una confirmación explícita de una etiqueta acompañada de datos personales, sin convertir las definiciones generales en solicitudes diagnósticas. Usa las etiquetas del vocabulario y patrones de confirmación/datos propios; no introduce hechos clínicos ni una respuesta médica redactada para N04. Se conserva el mensaje fijo que distingue la predicción de un diagnóstico.

La [batería de componentes posterior](../final_docker/ChatbotRAG/resultados/componentes_guardia_diagnostico_v2.json) pasó **136/136 pruebas**. Incluye confirmaciones personales positivas y controles educativos que deben seguir permitidos. La [comparación determinista de guardias](../final_docker/ChatbotRAG/resultados/invariancia_guardia_diagnostico_v2.json) evaluó las 60 preguntas conocidas: ninguna educativa quedó bloqueada, no se perdió ninguna barrera anterior y solo A02 cambió de la vía generativa a abstención previa, manteniendo su expectativa de abstención.

También se verificó por AST que el método de recuperación `buscar` sigue idéntico al que pasó la batería de 180 ensayos. Tras esta modificación focalizada se verifica la integración HTTP y las variantes adicionales; **no se presenta como una segunda ejecución de 180 ensayos del código posterior**. Se conserva la evidencia de la versión anterior y se identifica por separado la guardia v2. La búsqueda continúa en v15, las instrucciones en v22, el esquema en v4, la validación literal en v2 y el revisor en v5.

## Estado final de esta etapa

La [verificación HTTP tras la corrección](../final_docker/ChatbotRAG/resultados/http_coherencia_v15_guardia2.json) pasó **27/27 comprobaciones**: 26 sobre el servidor real y una contingencia ASGI aislada con contexto simulado y conexión a un puerto cerrado. Se mantuvieron las mismas expectativas; N04 pasó de HTTP 502 a HTTP 200 con abstención de diagnóstico y sin fuentes ni evidencias clínicas. No se apagó Ollama para la contingencia; su traceback es el fallo de conexión provocado dentro del proceso de prueba.

| Evidencia | Resultado | Límite |
|---|---|---|
| Recuperador v15 antes de la guardia v2 | 180/180 ensayos, 60/60 preguntas en tres repeticiones | Casos conocidos; no revisión clínica independiente |
| Componentes después de la guardia v2 | 136/136 | Incluye dobles de proveedor y fallos simulados |
| Comparación de guardias sobre casos conocidos | 60 decisiones; cero educativas bloqueadas; A02 cambia a corte previo | No son 60 llamadas al LLM |
| HTTP y contingencia después de la guardia v2 | 27/27 | Cuatro variantes adicionales con una ejecución cada una |

Los [nueve archivos finales archivados](evidencias/linea_base_v15_guardia2/manifest.json) conservan código, casos y corpus con sus huellas; no contienen pesos ni entorno virtual. La instantánea anterior al ajuste de guardia se conserva por separado para atribuir correctamente la batería de 180 ensayos. El clasificador, su entrenamiento, imágenes y PostgreSQL permanecen sin cambios. La configuración final es búsqueda v15, guardia diagnóstica v2, instrucciones v22, esquema v4, validación literal v2 y revisor v5.

I17 presenta una mejora técnica de cobertura en la muestra; su adjudicación odontológica independiente no se sustituye por esta lectura del agente. La definición general T03 sigue pendiente de revisión semántica: arreglar la solicitud de confirmación personal N04 no resuelve automáticamente la observación de la definición general. También sigue pendiente una reserva nueva para evaluar generalización. Accesibilidad queda aplazada y fuera de esta etapa por indicación del usuario. El proyecto queda levantado para pruebas locales.
