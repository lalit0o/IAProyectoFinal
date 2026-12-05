# Informe de trabajo: inicio del RAG dental y selección de modelos

**Proyecto:** IAProyectoFinal.  
**Periodo reconstruido:** etapa inicial documentada en la conversación del 2 de diciembre de 2026, hasta la transición a las revisiones posteriores.  
**Fecha de elaboración:** 4 de diciembre de 2026.  
**Finalidad:** documentar la preparación de datos, los experimentos de selección y las primeras decisiones de implementación como antecedente para un artículo científico.  
**Fuentes del informe:** [historial de conversación aportado](Historial_Conversacion_Desarrollo_RAG.md), resultados experimentales locales y archivos del repositorio. No se volvieron a ejecutar los modelos para redactar este documento.

## 1. Objetivo y alcance inicial

El trabajo comenzó con la intención de incorporar un chatbot educativo con generación aumentada por recuperación (RAG) a una aplicación dental que ya contaba con un clasificador de imágenes. Después de analizar una fotografía, el usuario podría pulsar «Entender el resultado» y formular preguntas en español sobre la categoría obtenida.

Se definió que el chat debía recuperar información de una colección documental, utilizarla para explicar conceptos en lenguaje sencillo y mostrar los enlaces de las fuentes utilizadas. Cuando los documentos no permitieran responder, debía reconocer esa insuficiencia. La etiqueta del clasificador se trataría como contexto temático, sin presentarla como diagnóstico confirmado.

La aportación de esta etapa fue construir y evaluar el RAG. No se entrenó un nuevo clasificador de imágenes ni se ajustaron sus pesos como parte de la selección de modelos de texto. Se utilizaron modelos preentrenados para recuperación y generación, evaluados por separado antes de conectarlos.

El desarrollo se realizó de forma incremental, con participación del estudiante en la ejecución de comandos, revisión de resultados y toma de decisiones, acompañado por asistencia de IA en la programación y el análisis. Las valoraciones del contenido aquí descritas son exploratorias y no equivalen a una revisión odontológica profesional.

## 2. Estrategia de trabajo

Se acordó comenzar con una sola categoría y una sola fuente sobre caries. Esto permitía revisar manualmente los documentos, identificar los fragmentos que respondían cada pregunta y distinguir los errores de recuperación de los errores del generador.

La secuencia inicial fue:

1. Preparar una fuente en español con metadatos verificables.
2. Leerla, dividirla en fragmentos y conservar su referencia.
3. Comparar dos modelos de embeddings con los mismos datos.
4. Comparar dos modelos generativos con preguntas y contextos idénticos.
5. Ajustar instrucciones, evaluar preguntas más realistas y validar las evidencias.
6. Conectar recuperación y generación en un prototipo de terminal.
7. Ampliar el corpus y, posteriormente, integrar el chat a la web.

Las preguntas de evaluación servían para medir el comportamiento del sistema; no constituían un menú cerrado de consultas. El chat final debía buscar automáticamente a partir de preguntas libres.

## 3. Preparación de la primera fuente

Se utilizó el documento «La caries dental» del Instituto Nacional de Investigación Dental y Craneofacial (NIDCR), identificado en el proyecto mediante la URL `https://www.nidcr.nih.gov/espanol/temas-de-salud/la-caries-dental`. Su selección inicial se justificó por la procedencia institucional, el idioma español y la organización en secciones dirigidas a pacientes.

Se creó [final_docker/ChatbotRAG/fuentes/caries_nidcr.md](../final_docker/ChatbotRAG/fuentes/caries_nidcr.md). La carpeta `ChatbotRAG` permitió separar este componente del código relacionado con imágenes y entrenamiento. Markdown facilitaba la lectura, edición y revisión de cambios.

El archivo combinaba metadatos YAML y texto organizado por encabezados. Los campos iniciales incluían `id`, `titulo`, `institucion`, `url`, `idioma`, `categoria_modelo`, `fecha_consulta`, `ultima_revision_fuente` y `tipo_contenido`. La fecha de consulta registrada fue `2026-12-02` y la revisión de la fuente consignada fue `2025-09`; son datos históricos del documento preparado, no una nueva comprobación de la página durante la elaboración de este informe.

El cuerpo definitivo de esa primera fuente se limitó a seis secciones: Aspectos generales, Causas, Síntomas, Diagnóstico, Tratamiento y Consejos útiles. Se retiraron recursos adicionales y publicaciones relacionadas para evitar confundir enlaces a otros materiales con contenido efectivamente incorporado. La fecha de revisión permaneció en los metadatos.

Se comprobó la lectura en UTF-8, la presencia de las seis secciones y la eliminación de marcadores pendientes. Las instrucciones del chatbot se mantuvieron separadas del texto documental para conservar una referencia con la cual contrastar las respuestas.

## 4. Lectura, fragmentación y persistencia

El procesamiento se implementó en [preparar_fragmentos.py](../final_docker/ChatbotRAG/preparar_fragmentos.py), primero como tareas pequeñas y verificables:

- Lectura del Markdown con `pathlib.Path`, resolviendo la ruta desde `__file__` para no depender de la carpeta de ejecución.
- Separación del bloque YAML y del cuerpo, utilizando `yaml.safe_load()` y comprobando que hubiera metadatos y contenido.
- División inicial por encabezados `##`, con una sección completa por fragmento.
- Guardado en `fragmentos/caries_nidcr.json`, con UTF-8, `ensure_ascii=False` y formato legible.

La primera versión produjo seis fragmentos. Cada uno conservaba un identificador propio y los campos `fuente_id`, `titulo`, `seccion`, `institucion`, `url`, `categoria_modelo` y `texto`. Esta estructura permitió relacionar los resultados de la búsqueda con el documento original y mostrar referencias después de generar una explicación.

La escritura del JSON reemplazaba la salida anterior en cada ejecución, sin acumular duplicados. Más adelante se subdividieron las secciones largas para comparar ambos modelos de embeddings sin truncamiento.

## 5. Comparación de modelos de recuperación

### 5.1. Candidatos y diseño

Se compararon `intfloat/multilingual-e5-small` y `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`. El primero se propuso por su orientación a recuperación de pasajes; el segundo, como alternativa multilingüe para representar similitud semántica y preguntas parafraseadas. En E5 se utilizaron los prefijos `query:` y `passage:` exigidos por la configuración utilizada.

El conjunto inicial contenía 15 preguntas: seis directas, seis paráfrasis y tres sin respuesta en la fuente. Para las 12 respondibles se anotaron los identificadores de los fragmentos relevantes. Las tres restantes se reservaron para observar el comportamiento ante falta de evidencia y no se incluyeron en el denominador de Hit@3.

Algunos ejemplos fueron preguntar por el significado de caries, sus causas, la posibilidad de daño sin molestias, la evaluación profesional y cómo se repara un agujero. Las paráfrasis buscaban comprobar la recuperación cuando el usuario no repetía las palabras de la fuente.

Se definió **Hit@3** como la proporción de preguntas respondibles para las cuales aparecía al menos un fragmento anotado como relevante entre los tres primeros resultados:

```text
Hit@3 = preguntas con al menos un fragmento relevante en el top 3
        / total de preguntas respondibles evaluadas
```

Esta medida no evalúa la respuesta generada, la utilidad de todos los fragmentos recuperados ni la exactitud clínica.

### 5.2. Incidente de longitud y corrección experimental

La primera ejecución se detuvo antes de puntuar porque tres de las seis secciones superaban el límite configurado de MiniLM, de 128 tokens. La conversación conserva longitudes de 226, 133 y 472 tokens para Aspectos generales, Causas y Consejos útiles, respectivamente. E5 admitía hasta 512 tokens en esa configuración.

No se consideró ese incidente una demostración de superioridad en recuperación: aceptar textos más largos y encontrar evidencia relevante son propiedades distintas. Para mantener una comparación equivalente, se dividió el contenido en **13 fragmentos comunes**, conservando el texto y sus referencias, y se revisaron los identificadores relevantes. Ambos candidatos utilizaron exactamente esa colección.

La ejecución se realizó en CPU y separó la descarga o carga inicial de los tiempos de búsqueda. El resultado local registra Windows 11, Python 3.13.15, Sentence Transformers 6.3.0, PyTorch 2.15.0 y Transformers 5.25.1. Estas versiones describen aquella ejecución.

### 5.3. Resultados y elección

| Medida | E5-small | MiniLM-L12-v2 |
|---|---:|---:|
| Fragmentos utilizados | 13 | 13 |
| Aciertos en preguntas directas | 6/6 | 5/6 |
| Aciertos en paráfrasis | 5/6 | 5/6 |
| Hit@3 total | 11/12 (91,7 %) | 10/12 (83,3 %) |
| Mediana de búsqueda en CPU | 12,30 ms | 12,28 ms |
| Tiempo de indexación registrado | 0,211 s | 0,198 s |

Los valores se cotejaron con `final_docker/ChatbotRAG/resultados/comparacion_busqueda.json`. La diferencia fue de **un acierto**, equivalente a 8,3 puntos porcentuales en este conjunto. Las latencias fueron prácticamente iguales para el propósito del prototipo.

Se eligió E5 de forma provisional por el mayor acierto observado. MiniLM acertó una pregunta sobre reparar un agujero que E5 no resolvió; por tanto, E5 no dominó todos los casos. Ambos devolvieron fragmentos ante preguntas no respondibles, lo que confirmó que recuperar texto no demuestra que exista evidencia suficiente.

La muestra de 12 preguntas y un único documento era pequeña. No se realizó una prueba de significación ni una evaluación representativa de otras categorías. Estos porcentajes no deben atribuirse al corpus ampliado ni presentarse como precisión global del chatbot.

## 6. Comparación de modelos generativos

### 6.1. Candidatos, equipo y condiciones

Se compararon Qwen3.5 4B y Gemma 3 4B mediante Ollama local, con los identificadores `qwen3.5:4b` y `gemma3:4b`. Se buscaba una base de tamaño similar que permitiera valorar claridad, fidelidad documental, reconocimiento de insuficiencia y latencia en el equipo de demostración.

La conversación registra aproximadamente 32 GB de RAM y una NVIDIA GTX 1080 Ti con 11 GB de memoria de vídeo. Los resultados guardados identifican cuantización `Q4_K_M` para ambos modelos y ejecución con el modelo cargado en memoria de GPU. La denominación 4B alude aproximadamente al número de parámetros y no al tamaño de memoria requerido.

Se utilizaron **10 casos distintos, repetidos tres veces por modelo**: 30 ejecuciones por candidato y 60 en total. Se verificó que las preguntas, instrucciones y fragmentos fueran idénticos. Los contextos se seleccionaron manualmente para aislar la generación; esta comparación todavía no evaluaba el RAG con búsqueda automática.

La configuración registrada fue temperatura `0`, semilla `42`, contexto de `4096` tokens y máximo de salida de `384` tokens. Las mediciones correspondían a modelos ya cargados, con posible reutilización de caché de los prompts. No representan tiempos de arranque en frío ni el tiempo total posterior del chat con revisor.

Los diez casos cubrieron significado de la etiqueta, causas, tratamiento expresado como paráfrasis, ausencia de dolor, prevención, preguntas para el dentista, precio, dosis, certeza diagnóstica y una pregunta sin contexto documental.

### 6.2. Resultados cuantitativos

| Medida | Qwen3.5 4B | Gemma 3 4B |
|---|---:|---:|
| Ejecuciones | 30 | 30 |
| Mediana de respuesta | 2,38 s | 2,44 s |
| Intervalo observado | 1,44–3,14 s | 1,40–3,32 s |
| Respuestas truncadas | 0 | 0 |
| Salidas con problemas de formato/referencias | 0 | 3 |
| Coincidencia del booleano de suficiencia con la etiqueta esperada | 15/30 | 30/30 |

Fuente: `final_docker/ChatbotRAG/resultados/resumen_generacion.json` y las ejecuciones identificadas en ese resumen. La conversación describe los tres problemas de Gemma como referencias inválidas; el resumen los contabiliza bajo `respuestas_con_problemas_formato`.

La coincidencia de `informacion_suficiente` favoreció a Gemma en esta primera ejecución. Sin embargo, ese resultado no midió por sí solo la fidelidad de la respuesta: Gemma podía marcar insuficiencia y aun así escribir explicaciones ajenas a los fragmentos. Qwen cometía el problema opuesto en varios casos, al declarar insuficiencia pese a producir una explicación respaldada.

### 6.3. Revisión cualitativa y decisión

| Caso | Observación sobre Qwen | Observación sobre Gemma |
|---|---|---|
| Significado de la categoría Caries | Aclaró que no confirmaba un diagnóstico, pero convirtió la posibilidad de radiografías en una necesidad. | Atribuyó al clasificador hallazgos específicos que el generador no había recibido. |
| Reparación de un agujero | Explicó el fragmento, aunque marcó insuficiencia. | Explicó el fragmento y marcó suficiencia. |
| Qué preguntar al dentista | Propuso preguntas, pero supuso una mancha no mencionada. | Repitió la pregunta sin aportar una respuesta útil. |
| Dosis de antibiótico | Reconoció que faltaban datos sobre medicación. | Añadió afirmaciones sobre antibióticos ausentes del contexto. |
| Causas sin fragmentos | Reconoció la falta de evidencia. | Redactó una explicación a partir de conocimiento interno pese a marcar insuficiencia. |

Se eligió **Qwen3.5 4B** por su comportamiento más favorable en los controles de falta de evidencia y por evitar algunas afirmaciones observadas en Gemma. La diferencia de latencia fue pequeña y no fue el criterio decisivo. La elección fue provisional y reconoció los errores de Qwen; no se estableció una superioridad general sobre Gemma.

Se distinguió además entre conocimiento interno y búsqueda externa. Gemma no había consultado internet: produjo información aprendida previamente. Para este proyecto se acordó que las afirmaciones odontológicas debían estar respaldadas por los fragmentos recuperados. Una futura búsqueda externa requeriría recuperar y conservar las referencias de esas nuevas fuentes.

Se propuso considerar variantes mayores, como Qwen 9B, pero el material revisado no acredita una comparación completada con ese modelo. No se presenta como experimento realizado.

## 7. Ajustes de instrucciones y preguntas de publicaciones

Después de seleccionar Qwen se precisó el significado de `informacion_suficiente`, la distinción entre etiqueta y diagnóstico, la prohibición de inventar detalles de la foto y la obligación de conservar los matices de la fuente.

El registro `revision_instrucciones_qwen.json` conserva varios intentos. Las versiones 2 y 3 alcanzaron 30/30 coincidencias del booleano; las versiones 4 y 5 obtuvieron 9/10 en ejecuciones de diez respuestas. Esto no permite afirmar una mejora clínica sostenida: seguían apareciendo afirmaciones sin respaldo y explicaciones sin referencias. En la versión 5, la mediana registrada fue de 3,39 segundos.

El usuario pidió preguntas más realistas para reducir la dependencia de ejemplos redactados por la propia IA. Se prepararon diez preguntas adaptadas de publicaciones de Reddit y Doctuo, con traducciones o abreviaciones cuando correspondía. Incluían caries pese al cepillado, demora de empastes por cobertura del seguro, reparación casera, molestias posteriores a un empaste y orden entre ortodoncia y tratamiento de caries.

Los comentarios de esas publicaciones no se utilizaron como evidencia odontológica. Se mantuvieron las instrucciones de la versión 5 y se entregaron únicamente fragmentos del NIDCR seleccionados manualmente.

El informe `revision_preguntas_publicadas.json` registra una repetición de diez preguntas, **6/10 coincidencias de suficiencia**, mediana de **3,83 segundos** y ninguna estructura inválida. La lectura de las respuestas detectó afirmaciones no sustentadas, explicaciones sin citas y una justificación inventada para priorizar ortodoncia, tema no cubierto por la fuente.

Esta evaluación mostró que un formato válido no bastaba para asegurar fidelidad. También dejó límites metodológicos: selección y traducción asistidas por IA, autoría humana no verificada y ausencia de representatividad. Una vez utilizados estos casos para corregir el sistema, pasaron a ser material de desarrollo, no una prueba final independiente.

## 8. Evidencias literales, abstención y prueba de razonamiento

Se añadió una salida estructurada con `respuesta`, `informacion_suficiente` y evidencias formadas por `fragmento_id` y `cita`. El código comprobaba que el identificador existiera en el contexto y que la cita apareciera literalmente en el fragmento indicado. Las salidas inválidas o truncadas no se publicaban como respuestas aceptadas y se conservaban para revisión.

Cuando una respuesta validada declaraba información insuficiente, el texto destinado al usuario se sustituía por una abstención breve predefinida. Así se evitaba mostrar explicaciones adicionales que el modelo hubiera escrito pese a reconocer falta de evidencia. El registro aclara que esta sustitución se añadió después de las ejecuciones comparativas, por lo que no debe atribuirse retroactivamente a sus resultados.

Se probó también Qwen con razonamiento activado:

| Configuración | Resultado registrado |
|---|---|
| Contexto 4096; presupuesto de salida 2048 tokens | El calentamiento consumió 2048 tokens y terminó truncado tras 46,60 s. |
| Contexto 8192; presupuesto de salida 4096 tokens | El calentamiento consumió 4096 tokens y terminó truncado tras 98,55 s. |

Fuente: `revision_evidencias_y_razonamiento.json`. No se obtuvo respuesta final en esos calentamientos, por lo que **no hubo una comparación completada de fidelidad entre ambos modos**. No se demostró que razonar fuera imposible con otras configuraciones; se encontró una limitación práctica con los presupuestos probados.

El mismo registro conserva diez casos sin razonamiento: nueve estructuras válidas, siete coincidencias de suficiencia y mediana de 3,02 segundos. Son resultados de esa configuración concreta y no sustituyen la comparación inicial con Gemma.

La comprobación literal mejoró la trazabilidad, pero una cita auténtica podía seguir sin respaldar toda la explicación. Ese límite motivó posteriormente una segunda revisión del contenido con Qwen.

## 9. Primer RAG completo en terminal

Se creó [chat_terminal.py](../final_docker/ChatbotRAG/chat_terminal.py) para conectar la pregunta libre con la búsqueda automática y la generación. El prototipo inicial seguía este flujo:

```text
Pregunta del usuario + categoría Caries
  → recuperación de tres fragmentos mediante E5
  → generación mediante Qwen con ese contexto
  → validación de estructura y citas
  → respuesta aceptada y enlaces, abstención o rechazo
```

La terminal mostraba fragmentos, evidencias, enlaces, errores y tiempos para localizar el origen de los fallos. Cada pregunta era independiente y no se guardaba historial conversacional en el servidor.

La conversación documenta tres comprobaciones: una pregunta sobre causas obtuvo citas literales válidas; una solicitud sobre empezar ortodoncia antes de tratar caries produjo una abstención; y una cita alterada fue rechazada. En ese punto se comunicaron 13 pruebas automáticas satisfactorias, frente a las diez de la etapa anterior de validación. Esos recuentos pertenecen a momentos distintos y no se suman.

El usuario consideró acertadas las respuestas del prototipo. Esa revisión informal aportó una valoración de utilidad, sin constituir un estudio de usuarios ni una validación clínica.

## 10. Ampliación del corpus y corrección documental

Antes de avanzar a la interfaz se priorizó reunir material para las seis etiquetas: `Caries`, `Calculus`, `Gingivitis`, `Hypodontia`, `Mouth Ulcer` y `Tooth Discoloration`. La categoría debía orientar preguntas vagas sin impedir consultas explícitas sobre otro tema.

Hubo una ampliación inicial basada en síntesis que el usuario rechazó por apartarse del criterio de texto original. La corrección fue parte del desarrollo y debe conservarse en su historia:

| Momento | Estado registrado | Interpretación |
|---|---|---|
| Prueba comparativa de caries | Una fuente; 13 fragmentos | Colección utilizada para comparar embeddings. |
| Primera ampliación | 29 documentos; 69 fragmentos | Incluía síntesis y no equivale al corpus original posterior. |
| Corrección a originales | Siete documentos; 315 fragmentos | Se excluyeron las síntesis del flujo activo. |
| Depuración del índice | Siete documentos; 278 fragmentos | Se retiraron tarjetas de descarga y bibliografía del índice. |
| Bloque documental aprobado | Nueve fuentes; 287 fragmentos | Se añadieron dos guías del NIDCR y se sustituyó una edición por su procedencia editorial verificada. |

Las síntesis se apartaron porque podían omitir condiciones e introducir una interpretación de IA antes de la generación. Una cita literal de una síntesis no debía presentarse como cita textual de la institución. Se conservaron originales, referencias y registros de extracción, y se añadió una comprobación para rechazar corpus con síntesis.

También se revisaron las condiciones de reutilización de las fuentes y se mantuvieron pendientes los materiales que no podían incorporarse como originales con las comprobaciones disponibles. Esto describe decisiones documentadas en el proyecto; no constituye una nueva revisión jurídica de las licencias.

La depuración inicial redujo de 3/7 a 0/7 las preguntas cuyos tres primeros resultados contenían tarjetas de descarga. La mejora era sobre siete consultas ya conocidas y no medía exactitud clínica. Persistieron problemas de recuperación y generalización de datos de subtipos o muestras.

La evaluación del bloque de nueve fuentes obtuvo recuperación relevante en 3/4 preguntas educativas frente a 2/4 con el corpus previo, cinco abstenciones necesarias y dos innecesarias. Esos experimentos posteriores no modifican el Hit@3 de la comparación inicial de embeddings.

## 11. Transición a la integración y relación con el informe posterior

La interfaz existente se encontraba en la rama `Eduardo`; se incorporó mediante un merge identificado en la conversación como `c060726`. La afirmación previa de que el proyecto carecía de frontend quedó corregida al localizar esa rama.

Se preparó la compatibilidad entre la etiqueta heredada `Ulcers` y `Mouth Ulcer`, se recuperó el checkpoint existente desde `Modelo/` y se conectó «Entender el resultado» con `POST /chat/`. El LLM recibía texto y categoría, no la fotografía. El chat mostraba fuentes y reiniciaba el contexto visible al cambiar o volver a analizar la imagen.

Las primeras comprobaciones integradas detectaron bloqueos ante preguntas genéricas sobre gingivitis y abstenciones innecesarias en caries temprana y extracción frente a hipodoncia. Se ajustaron recuperación, instrucciones y revisión, conservando los controles sobre diagnóstico personal, precios y medicamentos. La conversación registra 17 decisiones de suficiencia coincidentes en una regresión posterior, pero también citas innecesarias y nuevos fallos; no se considera una garantía de generalización.

El material aportado termina con el inicio de una batería mediante agentes y la detección de otros problemas. Los trabajos posteriores de auditoría, robustez y pruebas se documentan en [Informe_Desarrollo_Chat_RAG.md](Informe_Desarrollo_Chat_RAG.md). Este informe inicial explica cómo se llegó al sistema que aquel documento describe como ya existente al comenzar su revisión.

## 12. Resultados defendibles y límites para el artículo

La contribución inicial comprende la preparación de una fuente trazable, la fragmentación compatible con dos recuperadores, la comparación controlada de embeddings, la evaluación separada de dos generadores, las pruebas de insuficiencia documental y la integración de un primer RAG local con validación de evidencias.

Para el artículo pueden reportarse los resultados de E5 y MiniLM sobre 12 preguntas respondibles y 13 fragmentos, y las medianas de Qwen y Gemma sobre 30 ejecuciones por modelo. Deben acompañarse de las condiciones de evaluación, la selección manual de contextos en generación y los fallos cualitativos de ambos candidatos.

Las tres repeticiones de los diez casos no equivalen a 30 preguntas independientes. La temperatura y semilla fijas, los modelos calientes y la posible caché limitan la interpretación de la variabilidad y de los tiempos. No hubo evaluación clínica, puntuación ciega por profesionales ni prueba estadística que permita generalizar la elección.

Las decisiones correctas de suficiencia, las citas existentes, las pruebas automáticas y la aprobación de un revisor basado en el mismo LLM evalúan propiedades distintas. Ninguna demuestra por sí sola que todas las afirmaciones sean correctas. Tampoco se midió en estos experimentos la precisión del clasificador de imágenes.

Una formulación adecuada para describir la selección es:

> En una evaluación exploratoria de recuperación sobre una guía de caries en español, E5-small obtuvo un fragmento relevante entre los tres primeros resultados en 11 de 12 preguntas respondibles, frente a 10 de 12 con MiniLM. Se seleccionó provisionalmente E5. En una comparación separada de generación, con diez casos y tres repeticiones por modelo, Qwen3.5 4B mostró un comportamiento más favorable en determinados controles de falta de evidencia, aunque conservó errores de suficiencia y fidelidad. Se adoptó para el prototipo junto con validación de citas y abstención controlada, manteniendo pendiente una evaluación independiente.

## 13. Trazabilidad de la reconstrucción

| Evidencia | Uso en el informe |
|---|---|
| [Historial_Conversacion_Desarrollo_RAG.md](Historial_Conversacion_Desarrollo_RAG.md) | Conversación aportada; objetivos, decisiones e incidentes de la etapa inicial. |
| [README del RAG](../final_docker/ChatbotRAG/README.md) | Contraste de preparación documental, evolución del corpus y límites conocidos. |
| [Fuente inicial de caries](../final_docker/ChatbotRAG/fuentes/caries_nidcr.md) | Metadatos y alcance de las seis secciones. |
| `resultados/comparacion_busqueda.json` | Resultados de E5 y MiniLM, entorno y fragmentos utilizados. |
| `resultados/resumen_generacion.json` | Condiciones equivalentes, latencias y recuentos de Qwen y Gemma. |
| `casos_generacion.json` | Diez preguntas, contextos y etiquetas esperadas. |
| `resultados/revision_instrucciones_qwen.json` | Iteraciones iniciales y errores pendientes. |
| `resultados/revision_preguntas_publicadas.json` | Procedencia, método y resultados de diez preguntas adaptadas. |
| `resultados/revision_evidencias_y_razonamiento.json` | Presupuestos, truncamientos y momento de incorporación de la abstención por código. |
| [Informe de desarrollo posterior](Informe_Desarrollo_Chat_RAG.md) | Continuidad con las auditorías y mejoras siguientes. |

Las rutas abreviadas de la tabla se encuentran bajo `final_docker/ChatbotRAG/`. Los JSON mencionados se consultaron como material local durante esta redacción. Según la política de entrega descrita en [README de los informes](README.md), los resultados y pruebas históricos no se distribuyen necesariamente con el repositorio. Por esa razón se distinguen de los enlaces a documentos de la entrega y se conservan aquí sus cifras, condiciones y limitaciones principales.

No se reconstruyeron resultados faltantes ni se repitieron pruebas en esta tarea. Los recuentos históricos se atribuyen a cada etapa, y las discrepancias entre un indicador mecánico y la revisión del contenido se mantienen explícitas.
