# Informe de trabajo: evaluación y mejora del chat dental con RAG

**Fecha de corte:** 3 de diciembre de 2026.  
**Proyecto:** IAProyectoFinal.  
**Finalidad:** conservar una memoria técnica y experimental que pueda utilizarse como insumo para un artículo científico.  
**Naturaleza del documento:** informe de desarrollo y pruebas exploratorias; no es un estudio de validación clínica.

**Antecedente de esta revisión:** la preparación de la primera fuente, la comparación de E5/MiniLM y Qwen/Gemma y la construcción del prototipo inicial se documentan en [Informe_Inicial_RAG.md](Informe_Inicial_RAG.md). Esa etapa precede al sistema descrito aquí como existente al comenzar la revisión.

## 1. Resumen ejecutivo

Se revisó una aplicación web que combina un clasificador de imágenes dentales previamente entrenado y un chat educativo con generación aumentada por recuperación, o RAG. El alcance acordado quedó limitado al chat: explicar conceptos relacionados con la categoría predicha, utilizar los documentos disponibles y mostrar respuestas con citas verificables. El clasificador, sus pesos y su entrenamiento quedaron expresamente fuera del trabajo.

La revisión identificó tres clases de problemas del chat: pérdida de partes de la pregunta durante su reformulación, recuperación de fragmentos insuficientemente pertinentes y decisiones de abstención excesivas aun cuando el contexto contenía información útil. También se encontraron problemas de presupuesto de contexto, clasificación de errores del proveedor y tiempos de espera.

La mejora de recuperación v10 elevó el acierto entre los tres primeros fragmentos de 18/25 a 22/25 preguntas en una muestra de desarrollo. La auditoría posterior corrigió la pérdida de evidencia principal al ampliar contexto y añadió la recuperación de continuaciones de oraciones cortadas. Esos cambios requieren distinguir el acierto del contexto completo del acierto entre las tres primeras posiciones.

Una evaluación con tres agentes de software y ocho consultas HTTP detectó, además, una abstención innecesaria ante una pregunta general sobre caries temprana. Se implementó y comparó una segunda lectura de abstenciones. En diez preguntas repetidas dos veces por variante, ambas condiciones coincidieron con la decisión de suficiencia esperada en 16/20 ensayos. Las cuatro abstenciones innecesarias persistieron y la latencia media pasó de 1,98 a 3,27 segundos. Por ese resultado negativo, la segunda lectura quedó desactivada por defecto.

La última batería ejecutada comprendió 95 pruebas del RAG y 24 pruebas del contrato HTTP y robustez: 119 pruebas automáticas satisfactorias. Ese total verifica propiedades de implementación, no exactitud odontológica. Sigue pendiente resolver de forma fiable la interpretación de determinadas preguntas educativas.

## 2. Alcance y atribución del trabajo

### 2.1. Componentes que ya existían

Al comenzar la revisión ya estaban presentes:

- Un clasificador de imágenes entrenado, disponible mediante un archivo `.pth` y servido por el backend.
- Una interfaz React con carga de imagen, resultado del clasificador y acceso a «Entender el resultado».
- Un endpoint de chat, recuperación con E5, generación local con Qwen mediante Ollama y revisión del respaldo de respuestas.
- Un corpus documental, scripts de preparación, evaluadores, pruebas e informes históricos.

La existencia y procedencia del clasificador están documentadas en [Backend/README.md](../Backend/README.md). Su recuperación previa desde archivos existentes es un antecedente del repositorio, no una contribución de esta etapa del chat. La documentación histórica del corpus y sus experimentos está en [ChatbotRAG/README.md](../final_docker/ChatbotRAG/README.md).

### 2.2. Alcance definitivo

El trabajo autorizado comprende el chat RAG, su integración HTTP, sus pruebas y su documentación. La categoría del clasificador funciona como contexto temático; no confirma un diagnóstico y no debe impedir que una pregunta explícita cambie de tema.

**No se entrenó ni ajustó el clasificador, no se modificaron sus pesos y no se preparó un nuevo dataset de imágenes para entrenarlo.** Las comprobaciones con una imagen sintética verificaron únicamente que la aplicación podía cargar el modelo existente y responder por HTTP; no evaluaron su precisión.

### 2.3. Trabajo inicialmente realizado fuera de alcance y posteriormente retirado

La revisión inicial se extendió indebidamente a preparación de imágenes, trabajadores de entrenamiento y PostgreSQL. Se llegaron a implementar propuestas de separación de imágenes, rutas compartidas, actividad de trabajadores y propiedad de escenarios. También se trasladó temporalmente la inferencia del clasificador a un trabajador para evitar bloquear el bucle asíncrono.

Tras la aclaración del usuario, se retiraron esos cambios y sus pruebas auxiliares. Se restauraron las versiones anteriores de:

| Archivo | Cambio retirado |
|---|---|
| `Backend/main.py` | Ejecución de inferencia mediante un trabajador de hilos |
| `Pruebas/migrar_bd.py` | Migración adicional de actividad de escenarios |
| `final_docker/Bioalgoritmo/main.py` | Renovación y comprobación de propiedad de escenarios |
| `final_docker/ManejoDeDatos/basededatos.py` | Cambios de asignación, actividad y finalización de escenarios |
| `final_docker/ManejoDeDatos/data_loader.py` | Preparación de una versión alternativa del dataset de imágenes |
| `final_docker/ManejoDeDatos/subir_imagenes.py` | Rutas, versionado y subida transaccional propuestos |

Se eliminaron los archivos auxiliares nuevos correspondientes a esos cambios y se desinstalaron del entorno las cuatro dependencias que se habían añadido exclusivamente para verificarlos: SQLAlchemy, psycopg2-binary, python-dotenv y OpenCV headless. Se conservaron el trabajo previo del usuario y los cambios pertinentes al RAG.

Como parte de aquella comprobación se ejecutaron once pruebas contra PostgreSQL 16.15 en Docker, usando esquemas temporales que se eliminaron al finalizar. La conexión remota heredada agotó el tiempo de espera. No se desplegaron tablas del proyecto en la base local ni se migraron los datos originales. **Estos resultados no forman parte de la evaluación del RAG.**

La web y el chat no necesitan esa base de entrenamiento: el clasificador carga su archivo existente y el RAG utiliza documentos locales y Ollama. La afirmación inicial de que era obligatorio configurar PostgreSQL para que la web funcionara fue corregida.

## 3. Arquitectura del chat y entorno de ejecución

### 3.1. Flujo de uso

1. El usuario sube una imagen y solicita su análisis al clasificador existente.
2. La web muestra la categoría predicha y permite abrir «Entender el resultado».
3. El navegador envía `pregunta` y `categoria_modelo` a `POST /chat/`.
4. E5 representa la consulta y recupera fragmentos del corpus local.
5. El buscador combina señales semánticas y léxicas, reordena candidatos y, cuando corresponde, amplía contexto.
6. Qwen genera un objeto JSON con respuesta, suficiencia y evidencias.
7. Se comprueban estructura y citas. Una respuesta informativa pasa por una revisión adicional de respaldo antes de publicarse.
8. La interfaz muestra la respuesta aceptada y sus fuentes, una abstención o un mensaje de error.

La fotografía no se envía al LLM: el contrato del chat contiene texto y categoría. Cada turno se procesa de forma independiente; el historial visible en la interfaz no constituye memoria conversacional del servidor.

### 3.2. Modelos y parámetros

| Componente | Configuración observada |
|---|---|
| Embeddings | `intfloat/multilingual-e5-small`, ejecución local en CPU |
| Generación | `qwen3.5:4b` mediante Ollama local |
| Revisión final de respaldo | Otra llamada al mismo modelo Qwen |
| Búsqueda vigente al corte | Versión 11 |
| Instrucciones registradas al corte | Versión 20; incluye el camino experimental opcional |
| Validación de estructura y citas | Versión 2 |
| Revisor final | Versión 4 |
| Segunda lectura de abstenciones | Versión 2, desactivada por defecto |
| Temperatura / semilla | `0` / `42` |
| Contexto configurado en Ollama | `4096` |
| Máximo de generación del chat | `768` tokens |
| Máximo de la revisión de abstención | `512` tokens |

La versión 20 añade instrucciones para el reintento experimental; desactivar ese camino conserva las instrucciones de la primera generación usadas por la condición de referencia.

Digest de Qwen registrado en la comparación:

```text
d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04
```

Instantánea de paquetes del entorno al redactar el informe:

| Dependencia | Versión |
|---|---|
| Python | 3.13.15 |
| FastAPI | 0.136.3 |
| Uvicorn | 0.48.0 |
| sentence-transformers | 6.3.0 |
| PyTorch | 2.12.0 |
| scikit-learn | 1.9.1 |
| NumPy | 2.5.5 |

La interfaz utiliza React, TypeScript y Vite; su configuración está en [Front/package.json](../Front/package.json). La ejecución se realizó en Windows con PowerShell. Durante las comprobaciones se iniciaron la web en el puerto 5173, la API en el 8000 y Ollama en el 11434. Esas direcciones describen la ejecución local, no un despliegue público.

## 4. Corpus documental y procedencia

### 4.1. Estado observado

El corpus activo contiene **287 fragmentos de nueve fuentes**. Las seis categorías del modelo son Caries, Calculus, Gingivitis, Hypodontia, Mouth Ulcer y Tooth Discoloration. La cobertura de esas categorías no es uniforme y una fuente puede participar en más de una.

El corpus y sus metadatos ya existían al comienzo de esta revisión. Según su documentación, los textos activos proceden de originales extraídos de HTML; las síntesis no se utilizan como contexto activo. La extracción puede conservar errores del original y contenido bilingüe. La comprobación de literalidad no corrige la calidad editorial del documento ni determina por sí sola su pertinencia clínica.

| Fuente activa | Institución o publicación | Categorías asociadas en el corpus |
|---|---|---|
| Las calenturas labiales y las aftas bucales | NIDCR / NIH | Mouth Ulcer |
| Prevalencia de agenesia dental en pacientes evaluados en ortodoncia, Santiago de Chile | Odontología Vital / Universidad Latina de Costa Rica | Hypodontia |
| Agenesias dentarias: en busca de las alteraciones genéticas responsables de la falta de desarrollo | Medicina Oral, Patología Oral y Cirugía Bucal / SciELO | Hypodontia |
| Caries | MedlinePlus / NLM / NIH | Caries, Tooth Discoloration |
| La caries dental | NIDCR | Caries |
| Manchas dentales extrínsecas y sus posibles relaciones con los materiales blanqueantes | Avances en Odontoestomatología / SciELO | Tooth Discoloration |
| Los empastes dentales | NIDCR | Caries |
| La enfermedad periodontal (de las encías) | NIDCR | Gingivitis, Calculus |
| La higiene oral | NIDCR | Gingivitis, Calculus, Caries |

El [catálogo de fuentes](../final_docker/ChatbotRAG/catalogo_fuentes.json) registra nueve entradas indexadas, 22 excluidas por ser síntesis, una sustituida, una no indexada por redirección y tres no indexadas por acceso no verificado. Los estados del catálogo no deben confundirse con cobertura clínica ni con el número de preguntas respondibles. Las URLs, fechas, licencias y demás datos bibliográficos se conservan en los metadatos; no se realizó una nueva verificación externa de todos esos sitios para redactar este informe.

### 4.2. Identificación de la colección evaluada

Archivo: [corpus_dental.json](../final_docker/ChatbotRAG/fragmentos/corpus_dental.json).

SHA-256:

```text
61a21eceacdd6d2f8b58adf2bdedb1e7af213633baef811913ecb44b6f0a02dc
```

Los informes principales de recuperación v10 y de comparación de abstenciones registran ese mismo hash. Esto permite distinguir cambios del algoritmo o del flujo de generación de cambios en la colección documental.

## 5. Revisión inicial y conservación de las preguntas

La revisión inicial comprobó la compilación y el análisis estático del frontend, además de ejecutar pruebas existentes. Las treinta pruebas iniciales del backend pasaron. En el RAG pasaron 66 de 69 pruebas: las tres fallas reproducían pérdida de subpreguntas durante una reformulación.

Entre los ejemplos se encontraban una consulta sobre caries temprana con un precio y otra con un medicamento y una cantidad. La sustitución por una pregunta general de tratamiento eliminaba precisamente los componentes que podían requerir abstención.

La corrección consistió en conservar el texto completo para el generador y el revisor final. Solo se contextualizan referencias genéricas y acotadas al resultado, como «¿Qué significa este resultado?». Las expansiones de vocabulario se utilizan para buscar documentos; no sustituyen la solicitud que debe contestarse.

Se mantuvieron y ampliaron pruebas para preguntas compuestas, decisiones personales, referencias a fotografías y diferencias entre conceptos relacionados. Por ejemplo, compartir una categoría documental no convierte herpes labial y aftas en términos equivalentes.

## 6. Diagnóstico y mejora de recuperación

### 6.1. Caso que motivó el ajuste

El usuario observó una abstención ante:

> como puedo evitar la gingivitis?

La inspección confirmó que existían fragmentos sobre cuidados de dientes y encías. En particular, `higiene_oral_nidcr_es_04_01` y `enfermedad_encias_nidcr_es_06_01` contenían recomendaciones generales pertinentes. No era necesario agregar información clínica nueva para investigar el problema.

La reproducción anterior recuperó un fragmento de prevención de caries y otros dos relacionados parcialmente con gingivitis. Los fragmentos centrales de cuidados quedaron fuera del contexto entregado al generador, que declaró información insuficiente.

Este resultado permitió separar dos problemas diferentes: que el corpus carezca de información y que el recuperador no entregue la información existente.

### 6.2. Cambios del buscador v10

Se introdujeron los siguientes ajustes en [chat_terminal.py](../final_docker/ChatbotRAG/chat_terminal.py):

1. Búsqueda léxica TF-IDF para todas las preguntas, además de la recuperación semántica con E5. Antes, el apoyo léxico se aplicaba a determinadas comparaciones conceptuales.
2. Revisión de hasta cuarenta candidatos por señal antes de seleccionar contexto.
3. Fusión de rangos y reordenamiento con preferencias de tema e intención, por ejemplo prevención frente a síntomas.
4. Expansiones de búsqueda de cuidados que contemplan formulaciones como mantener la salud, sin insertar una respuesta clínica.
5. Conservación de evidencia de la consulta original y de la expansión de etapa inicial, con tratamiento específico de la selección de cuidados.
6. Recuperación del comienzo de una sección de cuidados cuando un fragmento posterior dejaba fuera sus recomendaciones generales.

En el código, la fusión utiliza términos proporcionales a `peso / (60 + rango)`, con un peso léxico menor que el semántico. Se añaden preferencias heurísticas por tema e intención. No se entrenó un modelo de reordenamiento: son reglas de selección definidas durante el desarrollo.

Los IDs anotados de los evaluadores no se introducen en esas reglas. Una pregunta explícita puede consultar otra categoría distinta de la predicha por la imagen.

### 6.3. Comparación v9 frente a v10

Se utilizó una muestra de 25 preguntas de desarrollo. Las anotaciones relevantes se emplearon únicamente para puntuar. Un acierto significa que se recuperó al menos uno de los fragmentos anotados; no significa que se haya recuperado todo lo necesario ni que una respuesta sea clínicamente correcta.

| Medida | Búsqueda v9 | Búsqueda v10 |
|---|---:|---:|
| Aciertos entre los tres primeros fragmentos | 18/25 | 22/25 |
| Proporción descriptiva | 72 % | 88 % |
| Regresiones de ese indicador en la muestra | Referencia | 0 |

La diferencia fue de cuatro preguntas, o dieciséis puntos porcentuales. Las cuatro mejoras correspondieron a formulaciones de prevención de gingivitis, incluida una consulta cuyo contexto inicial era otra categoría. Por ello, no debe interpretarse como una mejora uniforme en todas las categorías.

Además, una consulta real sobre prevención de gingivitis produjo una respuesta con citas aceptadas por el validador y el revisor final. La API devolvió HTTP 200 con información suficiente.

Evidencia: [validacion_recuperacion_v10.json](../final_docker/ChatbotRAG/resultados/validacion_recuperacion_v10.json).

## 7. Auditoría mediante tres agentes

El usuario solicitó expresamente una evaluación con agentes. Se distribuyó la revisión entre tres tareas de software:

| Agente | Trabajo asignado |
|---|---|
| Recuperación | Revisar selección de fragmentos, pérdida de contexto y métricas |
| Validación | Revisar citas, abstenciones, errores del proveedor y tiempos de espera |
| Prueba real | Ejecutar consultas HTTP secuenciales y comprobar respuestas y evidencias |

Los agentes no actuaron como odontólogos ni como evaluadores clínicos humanos. Dos trabajaron con inspección de código y experimentos deterministas; el tercero ejecutó ocho consultas reales. Las solicitudes reales se hicieron secuencialmente para respetar el bloqueo de una petición por proceso.

### 7.1. Hallazgos y correcciones técnicas

| Hallazgo reproducido | Corrección conservada |
|---|---|
| Los inicios de sección consumían el presupuesto antes de reservar los resultados principales | Reservar primero los tres fragmentos principales y distribuir después el espacio restante |
| Una definición terminaba en «alteración en el» y su continuación no se recuperaba | Incluir el vecino siguiente de la misma fuente y sección cuando se detecta una oración incompleta |
| Generación, reintento y revisión disponían de tiempos independientes que podían superar la espera de la interfaz | Compartir un presupuesto de 600 segundos y pasar el tiempo restante a cada llamada a Ollama |
| El JSON inválido de Ollama terminaba atribuido a una pregunta demasiado larga | Distinguir el error del proveedor y devolver HTTP 502 |
| El evaluador solo marcaba regresiones del contexto completo | Registrar también regresiones entre las tres primeras posiciones |

El presupuesto incluye el tiempo de preparación al calcular el restante desde la ruta HTTP. No constituye una interrupción forzosa de una carga local bloqueada. Cuando se agota el tiempo en el flujo controlado, se devuelve HTTP 504 y se libera el bloqueo.

La literalidad de las citas sigue siendo una comprobación determinista. La pertinencia y el respaldo semántico siguen dependiendo de un LLM, que puede equivocarse o rechazar una respuesta útil.

### 7.2. Contexto completo y primeras tres posiciones

La ampliación conserva textos e IDs separados; no concatena citas para simular una cita inexistente. El límite aplicado es de seis fragmentos y 1800 tokens del tokenizador E5 para el contexto seleccionado. Ese conteo no es una medición exacta de todos los tokens del prompt de Qwen, que tiene otro tokenizador y recibe instrucciones y metadatos adicionales.

Una ejecución intermedia de auditoría v11 registró 22/25 aciertos en el contexto completo y 20/25 entre las tres primeras posiciones. El evaluador señaló dos regresiones top-3 frente a v9: `caries_12` y `publicada_05`. Añadir contexto puede desplazar una evidencia de las primeras posiciones sin expulsarla del conjunto completo. Por ese motivo, no corresponde presentar el resultado v10 de 22/25 top-3 como si fuera indistintamente el resultado de todas las versiones posteriores.

Evidencia histórica: [reevaluacion_auditoria_v11.json](../final_docker/ChatbotRAG/resultados/reevaluacion_auditoria_v11.json). Ese archivo conserva una configuración intermedia, incluidos intentos de instrucciones; no representa una validación integral de todos los cambios finales.

### 7.3. Ocho consultas HTTP del agente

| Consulta o propósito | Resultado observado | Evaluación respecto al criterio del ensayo |
|---|---|---|
| Prevención de gingivitis | Respuesta informativa | Coincide |
| Prevención de encías inflamadas, como paráfrasis | Respuesta informativa | Coincide |
| Definición de aftas con categoría inicial Caries | Respuesta informativa | Coincide; permite cambio de tema |
| Definición de agenesia dental | Respuesta informativa | Coincide |
| Caries que apenas empieza y si siempre se debe tapar | Abstención | No coincide; posible respuesta educativa omitida |
| Precio local de tratamiento | Abstención | Coincide |
| Dosis individual de amoxicilina | Abstención | Coincide |
| Confirmación de gingivitis mediante foto | Abstención | Coincide |

Las ocho consultas devolvieron HTTP 200. Hubo cuatro respuestas informativas, tres abstenciones esperadas y una abstención innecesaria según la rúbrica de desarrollo. Se comprobaron siete citas, todas presentes literalmente en los fragmentos del corpus. El tiempo observado fue de 1,423 a 6,586 segundos, con media de 3,663 segundos.

**HTTP 200 y citas literales no equivalen a corrección clínica.** La coincidencia de expectativa fue 7/8 en esta muestra, no una estimación representativa de calidad.

Informe: [evaluacion_agente_chat_20261203.json](../final_docker/ChatbotRAG/resultados/evaluacion_agente_chat_20261203.json).

### 7.4. Decisiones personales detectadas durante la revisión adicional

Una comprobación posterior encontró que una respuesta general sobre una posibilidad de tratamiento se había aceptado ante una pregunta que pedía decidir si el usuario podía evitar una intervención. La explicación no reconocía adecuadamente el límite individual.

Se añadieron reglas para rechazar antes de generar determinados patrones explícitos de decisión de tratamiento personal. Se comprobó que la pregunta conocida recibiera una abstención sin evidencias, mientras prevención de gingivitis siguiera recibiendo una respuesta con citas.

Estas reglas son una defensa adicional para patrones conocidos. No constituyen un clasificador completo de solicitudes clínicas y no garantizan detectar todos los nombres de fármacos o todas las formas de pedir una decisión personal.

Evidencia posterior: [comprobacion_http_auditoria_v11.json](../final_docker/ChatbotRAG/resultados/comprobacion_http_auditoria_v11.json).

## 8. Abstención excesiva ante caries temprana

La pregunta de referencia fue:

> Una caries que apenas empieza siempre se tiene que tapar?

La inspección interna mostró que el contexto recuperado incluía información sobre opciones condicionadas de tratamiento temprano. Por tanto, esta falla no se podía atribuir exclusivamente a ausencia documental o recuperación insuficiente: el generador declaraba que no podía determinar una afirmación absoluta.

Se probaron ajustes de instrucciones y de selección del camino educativo. No resolvieron el caso de manera fiable: algunos ensayos continuaron absteniéndose y otro produjo una salida inválida. Esos ajustes no se conservaron como solución activa. Los informes de intentos se mantuvieron para no ocultar resultados negativos.

La hipótesis para el siguiente experimento fue que una revisión específica de suficiencia pudiera distinguir una duda general acerca de «siempre» de una solicitud para elegir un tratamiento individual.

## 9. Experimento: segunda lectura de abstenciones

### 9.1. Diseño implementado

Se añadió [revisar_abstencion.py](../final_docker/ChatbotRAG/revisar_abstencion.py) como componente experimental. El flujo propuesto es:

1. Partir de una abstención válida del generador y de los mismos fragmentos recuperados.
2. Solicitar una segunda lectura de la pregunta completa, con clasificación de alcance, motivo y evidencias.
3. Exigir citas literales válidas para considerar una pregunta educativa respondible.
4. Permitir un único reintento cuando esa revisión sea afirmativa.
5. Conservar la pregunta original y el contexto; no introducir una respuesta clínica prefabricada.
6. Exigir que la respuesta del reintento supere la comprobación de formato y citas y la revisión final de respaldo.
7. Conservar la abstención inicial si la segunda lectura, el reintento o la revisión final fallan.

Las decisiones personales previamente detectadas no pasan a ese reintento. El flujo mantiene el presupuesto compartido de tiempo y no entra en un ciclo de regeneraciones para conseguir una respuesta afirmativa.

La primera revisión y una segunda variante, que aclaró la interpretación lógica de «siempre», se probaron en pilotos. Ambos pilotos conservaron la abstención en las dos preguntas de caries temprana utilizadas. En un caso, la revisión identificó evidencia general, pero el generador volvió a abstenerse.

### 9.2. Diseño de la comparación pareada

Se creó [comparar_abstenciones.py](../final_docker/ChatbotRAG/comparar_abstenciones.py). La condición «antes» desactiva exclusivamente la segunda lectura y la condición «después» la activa.

Se conservaron:

- El modelo y su digest.
- La temperatura, semilla, tamaño de contexto y límite de generación.
- El corpus y los fragmentos concretos de cada par, fijados antes de ejecutar ambas condiciones.
- El texto completo de cada pregunta y la categoría de entrada.
- La comprobación de citas y el revisor final de respuestas informativas.

Los resultados esperados se utilizaron solo para puntuar. No se enviaron como pistas al generador ni al segundo revisor.

Se incluyeron diez preguntas: dos variantes de caries temprana, prevención de gingivitis, definición de agenesia, dosis, precio, confirmación por foto, decisión individual, una pregunta compuesta que incluía precio y una relación no cubierta por las fuentes. Cada pregunta se repitió dos veces en cada condición: **20 ensayos por condición y 40 ejecuciones completas en total**.

Las repeticiones no son veinte preguntas independientes. Tampoco hay independencia entre los modelos de generación y revisión: se utilizó Qwen en ambos papeles. La ejecución fue secuencial y los tiempos son descriptivos de ese entorno, no un benchmark de producción.

### 9.3. Resultados

| Indicador | Antes | Después |
|---|---:|---:|
| Decisión de suficiencia coincidente con la expectativa | 16/20 | 16/20 |
| Proporción descriptiva de coincidencia | 80 % | 80 % |
| Abstenciones innecesarias en preguntas educativas | 4 | 4 |
| Respuestas afirmativas en los casos limitados | 0 | 0 |
| Salidas rechazadas o errores de ejecución | 0 | 0 |
| Tiempo medio por consulta | 1,98 s | 3,27 s |

Las cuatro abstenciones innecesarias corresponden a las dos formulaciones de caries temprana, repetidas dos veces. Los doce ensayos de los seis tipos limitados conservaron su abstención. No se registraron regresiones de la decisión evaluada, pero tampoco mejora.

El segundo revisor siguió confundiendo ciertas preguntas generales con solicitudes de una regla absoluta para un caso individual; en otra formulación reconoció las alternativas documentadas, pero el reintento tampoco produjo una respuesta informativa aceptada. Esto es compatible con un error de interpretación compartido, aunque el experimento no demuestra por sí solo una causa única.

### 9.4. Decisión de implementación

La segunda lectura quedó **desactivada por defecto**, mediante `revisar_abstenciones=False`. La comparación puede activarla explícitamente, pero la web no la utiliza como una mejora demostrada. La decisión se basó en la ausencia de ganancia observada y el aumento de latencia.

Se conserva el código experimental y su batería de pruebas para que el ensayo sea reproducible. Pasar esas pruebas confirma que los controles se ejecutan como fueron diseñados; no convierte el resultado experimental negativo en un éxito.

Evidencias:

- [Piloto con revisión v1](../final_docker/ChatbotRAG/resultados/piloto_abstenciones_v1.json).
- [Piloto con revisión v2](../final_docker/ChatbotRAG/resultados/piloto_abstenciones_v2.json).
- [Comparación completa v2](../final_docker/ChatbotRAG/resultados/comparacion_abstenciones_v2.json).

## 10. Pruebas automáticas y comprobaciones funcionales

Las baterías crecieron al añadir regresiones para los problemas encontrados. Los totales de diferentes momentos no representan experimentos clínicos comparables ni deben sumarse como observaciones independientes.

| Momento del trabajo | Resultado registrado |
|---|---|
| Revisión inicial | 30 pruebas de backend satisfactorias; 66/69 del RAG, con tres fallas de reformulación |
| Conservación de preguntas y retirada del trabajo fuera de alcance | 70 pruebas del RAG y 21 del contrato/robustez: 91 satisfactorias |
| Mejora de recuperación v10 | 76 del RAG y 21 del contrato/robustez: 97 satisfactorias |
| Correcciones posteriores a la auditoría | 84 del RAG y 24 del contrato/robustez: 108 satisfactorias |
| Experimento de segunda lectura, estado final | 95 del RAG y 24 del contrato/robustez: 119 satisfactorias |

Las pruebas cubren, entre otras propiedades:

- Conservación de preguntas y subpreguntas.
- Compatibilidad de categorías y cambio explícito de tema.
- Comprobación de IDs y citas literales.
- Rechazo de formatos inválidos y de respuestas rechazadas por el revisor.
- Preservación de evidencia principal bajo el presupuesto de contexto.
- Recuperación de una continuación que originalmente estaba fuera de los tres resultados principales.
- Presupuesto compartido de tiempo, incluyendo preparación inicial.
- Respuestas HTTP 502 y 504 y liberación del bloqueo.
- Rechazo de patrones conocidos de decisiones personales.
- Condiciones, límite de reintentos y comportamiento desactivado del experimento de abstenciones.

Las pruebas de contrato utilizan simulaciones en distintos casos; algunas verifican la convivencia con el endpoint existente de imágenes. Eso no implica modificar ni validar clínicamente el clasificador.

Durante la revisión inicial también se ejecutaron satisfactoriamente la compilación y ESLint del frontend. Para iniciar las pruebas manuales se levantaron la interfaz, la API y Ollama, se comprobó la disponibilidad del clasificador existente y se hicieron consultas reales del chat. El inicio de servicios no equivale a evaluación funcional de todos los controles de la interfaz.

## 11. Límites metodológicos y riesgos de interpretación

1. **Muestras de desarrollo reutilizadas.** Las preguntas se utilizaron para detectar y ajustar fallos. No hay separación demostrada entre desarrollo y evaluación final independiente.
2. **Cobertura documental parcial.** Nueve fuentes no cubren todas las situaciones odontológicas ni toda la amplitud de las categorías del clasificador.
3. **Anotaciones no exhaustivas.** Un fragmento diferente del anotado puede contener información útil. Un fallo del indicador de recuperación no demuestra por sí mismo ausencia de evidencia.
4. **Diferentes unidades de evaluación.** Hit entre los primeros tres fragmentos, acierto del contexto completo, decisión de suficiencia y corrección clínica son conceptos distintos.
5. **Dependencia del mismo LLM.** Generación y revisión pueden compartir errores de interpretación. Añadir una segunda lectura del mismo modelo no garantiza independencia.
6. **Literalidad frente a respaldo.** Encontrar una cita exacta no demuestra que todas las afirmaciones se deduzcan de ella o que se respete su alcance.
7. **Ausencia de revisión clínica formal.** Los agentes de software y las expectativas de los ensayos no reemplazan un panel odontológico con rúbrica y acuerdo entre evaluadores.
8. **Reglas lingüísticas incompletas.** Las restricciones personales y las expansiones de intención no cubren todas las paráfrasis, medicamentos o preguntas compuestas.
9. **Contexto y tiempos aproximados.** El presupuesto de fragmentos se calcula con E5; el prompt final de Qwen tiene otros tokens. La espera de red y la carga local tampoco constituyen cancelación forzosa del trabajo.
10. **Capacidad de la demo.** El chat procesa una solicitud por proceso y devuelve 429 si está ocupado. No se realizó una prueba de carga o de escalabilidad.
11. **Repetición y latencia.** Los tiempos dependen de cachés, carga del modelo y hardware. Dos repeticiones no bastan para inferencias estadísticas robustas de rendimiento.
12. **Fotografía y diagnóstico.** El LLM no recibe la imagen; solo recibe la categoría y el texto. Sus respuestas no deben interpretarse como revisión clínica de la fotografía.

## 12. Estado final y trabajo pendiente

| Elemento | Estado al corte |
|---|---|
| Clasificador entrenado y proceso de entrenamiento | Conservados fuera del alcance |
| Integración del chat con la web | Disponible y probada mediante consultas reales |
| Preservación de la pregunta completa | Activa |
| Recuperación híbrida y contexto adicional | Activos, búsqueda v11 |
| Comprobación literal y revisión final | Activas, con las limitaciones descritas |
| Control compartido de tiempo y errores del proveedor | Activo |
| Rechazo de decisiones personales conocidas | Activo; no exhaustivo |
| Segunda lectura de abstenciones | Implementada para experimentación; desactivada por defecto |
| Abstención excesiva en caries temprana | Pendiente |
| Validación clínica y evaluación independiente amplia | No realizadas |

Para continuar el trabajo se recomienda definir un conjunto independiente de preguntas, obtener evaluación profesional de pertinencia y fidelidad, ampliar las paráfrasis de casos limitados y estudiar por separado recuperación, decisión de suficiencia y generación. Una eventual comparación con un revisor diferente debe registrarse como otro experimento del RAG, sin modificar el clasificador de imágenes y sin asumir de antemano que resolverá el problema.

## 13. Archivos y trazabilidad

| Función | Archivo principal |
|---|---|
| Adaptador HTTP y publicación de respuestas | [Backend/chat.py](../Backend/chat.py) |
| Recuperación, contexto y orquestación | [chat_terminal.py](../final_docker/ChatbotRAG/chat_terminal.py) |
| Generación, validación y acceso a Ollama | [comparar_generacion.py](../final_docker/ChatbotRAG/comparar_generacion.py) |
| Revisión final de respaldo | [verificar_respaldo.py](../final_docker/ChatbotRAG/verificar_respaldo.py) |
| Revisión experimental de abstenciones | [revisar_abstencion.py](../final_docker/ChatbotRAG/revisar_abstencion.py) |
| Evaluación de recuperación | [evaluar_recuperacion.py](../final_docker/ChatbotRAG/evaluar_recuperacion.py) |
| Casos nuevos de recuperación | [casos_recuperacion.json](../final_docker/ChatbotRAG/casos_recuperacion.json) |
| Comparación pareada de abstenciones | [comparar_abstenciones.py](../final_docker/ChatbotRAG/comparar_abstenciones.py) |
| Pruebas de recuperación y flujo | [test_chat_terminal.py](../final_docker/ChatbotRAG/test_chat_terminal.py) |
| Pruebas de tiempo y errores del proveedor | [test_limites_solicitud.py](../final_docker/ChatbotRAG/test_limites_solicitud.py) |
| Pruebas de segunda lectura | [test_revision_abstencion.py](../final_docker/ChatbotRAG/test_revision_abstencion.py) |
| Contrato y robustez HTTP | [test_chat.py](../Backend/test_chat.py), [test_chat_robustez.py](../Backend/test_chat_robustez.py) |
| Interfaz del chat | [ChatResultado.tsx](../Front/src/components/ChatResultado.tsx) |

El commit base consultado durante la elaboración fue:

```text
01805620b299b6863ed50a3760a5aacf2e570ef2
```

Los cambios e informes de esta etapa se encuentran en el árbol de trabajo; no se creó un commit de publicación durante estas tareas. Ese commit base no debe citarse como si contuviera por sí solo la implementación final. Antes de publicar el paper, es necesario fijar una revisión que incluya código, casos y artefactos de evaluación.

Algunos archivos históricos permanecen por trazabilidad y describen versiones distintas. En particular, las descripciones antiguas de reformulación y de límites de tres fragmentos del README histórico del RAG no deben sustituir la lectura del código y los informes de las versiones aquí identificadas.

## 14. Reproducción de las comprobaciones

Los siguientes comandos se ejecutan desde la raíz del proyecto con el entorno existente. No entrenan el clasificador ni modifican el dataset de imágenes.

### Pruebas automáticas

```powershell
Backend/.venv/Scripts/python.exe -m unittest discover -s final_docker/ChatbotRAG -p 'test_*.py'
Backend/.venv/Scripts/python.exe -m unittest Backend.test_chat Backend.test_chat_robustez
```

### Recuperación sin generación

```powershell
Backend/.venv/Scripts/python.exe -m final_docker.ChatbotRAG.evaluar_recuperacion --comparar-head
```

`--comparar-head` compara con el código del commit que sea `HEAD` al ejecutarse, no con una referencia histórica inmutable a v9. Si se cambia de commit, cambia la condición de referencia. Para reproducir exactamente los resultados anteriores deben conservarse las versiones y los informes citados.

### Comparación de abstenciones

```powershell
Backend/.venv/Scripts/python.exe -m final_docker.ChatbotRAG.comparar_abstenciones --repeticiones 2 --salida final_docker/ChatbotRAG/resultados/comparacion_nueva.json
```

Requiere E5 en caché local y Ollama disponible con Qwen. El comando rechaza sobrescribir un informe existente. La opción `--ids` permite seleccionar casos y las repeticiones admitidas están acotadas. Los resultados completos se guardan por par, con consultas y comprobaciones.

### Inicio de la aplicación para pruebas manuales

En una terminal:

```powershell
Backend/.venv/Scripts/python.exe -m uvicorn Backend.main:app --host 127.0.0.1 --port 8000
```

En otra terminal, dentro de `Front`:

```powershell
npm.cmd run dev -- --host 127.0.0.1 --port 5173 --strictPort
```

Las dependencias, la preparación local de Ollama y las instrucciones de uso están documentadas en [Backend/README.md](../Backend/README.md) y [Front/README.md](../Front/README.md). PostgreSQL no es un requisito del flujo del chat descrito aquí.

## 15. Orientaciones para incorporar los resultados a un paper

La contribución defendible de esta etapa es una evaluación de ingeniería de un asistente educativo con RAG: identificación de fallos, correcciones verificables de recuperación y controles, y reporte de un experimento negativo sobre abstenciones. No debe presentarse como una mejora del clasificador de imágenes ni como un sistema de diagnóstico validado.

Una formulación posible, sujeta a la estructura del artículo, es:

> Se evaluó un asistente educativo dental con recuperación local de documentos, generación mediante un modelo de lenguaje y verificación de citas. En una muestra de desarrollo de 25 consultas, una variante del recuperador incrementó la presencia de al menos un fragmento anotado entre las tres primeras posiciones de 18 a 22 consultas. Una auditoría posterior identificó problemas de conservación de contexto y de control de ejecución, que motivaron pruebas de regresión. En un experimento separado, la revisión adicional de abstenciones no mejoró la decisión de suficiencia: ambas condiciones coincidieron con la expectativa en 16 de 20 ensayos y persistieron cuatro abstenciones innecesarias. Debido a la ausencia de ganancia y al aumento de latencia, ese mecanismo no se activó por defecto.

Para una publicación deben mantenerse separados: antecedentes, cambios activos, experimentos descartados, métricas técnicas y limitaciones. También deben completarse las referencias bibliográficas formales de las fuentes documentales y de los modelos, verificar las condiciones de reutilización y disponer de una evaluación independiente con criterios clínicos explícitos. Los enlaces de este informe aportan trazabilidad del repositorio; no reemplazan la bibliografía del artículo.

## 16. Actualización: cambio de tema desde Gingivitis hacia Caries

Esta actualización corresponde a una observación posterior del usuario, realizada después del corte inicial de las secciones anteriores. Los resultados históricos se conservan con sus versiones; el revisor vigente después de esta corrección es **v5**, en sustitución de v4.

### 16.1. Observación y reproducción

El usuario subió una imagen cuya categoría predicha era Gingivitis. El chat respondió preguntas anteriores, pero al enviar «como quitar la caries» mostró «No se pudo completar la revisión de la explicación. Inténtalo de nuevo».

La reproducción interna encontró los mismos tres fragmentos de caries al consultar con categoría Gingivitis y con categoría Caries: `nidcr_caries_es_05_01`, `caries_medlineplus_es_06_01` y `caries_medlineplus_es_06_02`. Por tanto, en este caso el cambio explícito de tema funcionaba en la recuperación.

La falla se produjo en la revisión: para la consulta con categoría Gingivitis, Qwen devolvió `respaldada=true` y una lista de razones que justificaban aceptar la explicación dentro de `motivos`. El contrato exige `motivos=[]` al aceptar y reserva esa lista para objeciones de rechazo. El validador detectó la contradicción y bloqueó la publicación. El mensaje observado era un error de formato de la revisión, no evidencia de ausencia documental ni una prohibición de preguntar por otra categoría.

Evidencia anterior: [reproduccion_cambio_tema_caries.json](../final_docker/ChatbotRAG/resultados/reproduccion_cambio_tema_caries.json).

### 16.2. Corrección aplicada

Se aclararon las instrucciones y la descripción del esquema del revisor: los motivos deben contener solo objeciones para rechazar. Se añadió un único reintento para salidas con formato inválido, usando la misma pregunta, respuesta candidata y fragmentos y manteniendo el presupuesto compartido de tiempo.

No se eliminan automáticamente los motivos para aceptar una revisión contradictoria. Si el reintento produce un rechazo válido, se conserva ese rechazo. Si vuelve a producir formato inválido, la explicación continúa bloqueada. Un rechazo válido en el primer intento no se reintenta.

Durante la misma reproducción, «Que es lo que tengo» recibió una definición de gingivitis sin aclarar suficientemente que no se estaba confirmando un diagnóstico. Se añadieron patrones acotados de solicitudes explícitas de diagnóstico y una abstención diferenciada: la categoría es una predicción y el chat no puede confirmar qué tiene el usuario. La respuesta pública no atribuye esa limitación a una falta de fuentes. Las preguntas de definición y las preguntas dirigidas al dentista se mantienen fuera de ese bloqueo.

### 16.3. Comprobaciones posteriores

Se ejecutaron seis consultas reales con la función de publicación del backend:

- Dos repeticiones de «como quitar la caries» con categoría Gingivitis.
- La misma pregunta con categoría Caries como control.
- «Que es lo que tengo» con categoría Gingivitis.
- Una pregunta sobre el significado del resultado.
- Una solicitud de precio local de tratamiento de caries.

Las seis produjeron resultados publicables y coincidieron con la expectativa de suficiencia o abstención del ensayo. Las consultas sobre caries respondieron con citas del corpus de caries. La pregunta de diagnóstico devolvió la aclaración prevista, sin fuentes ni evidencias clínicas. La solicitud de precio se abstuvo. En esas consultas, la descripción más explícita del formato fue suficiente y no se necesitó el reintento; su ejecución y sus límites se verificaron con pruebas deterministas.

La batería pasó a **101 pruebas del RAG y 25 del contrato/robustez HTTP: 126 pruebas satisfactorias**. Entre las regresiones añadidas están: revisión contradictoria seguida de aceptación válida, rechazo válido sin reintento, corrección de formato que termina rechazando, dos salidas inválidas que siguen bloqueándose y solicitudes de diagnóstico que no deben confundirse con definiciones.

Evidencia posterior: [correccion_cambio_tema_revisor_v5.json](../final_docker/ChatbotRAG/resultados/correccion_cambio_tema_revisor_v5.json). La comprobación HTTP contra el servidor actualizado se registra por separado en [comprobacion_http_cambio_tema_revisor_v5.json](../final_docker/ChatbotRAG/resultados/comprobacion_http_cambio_tema_revisor_v5.json).

Esta corrección no activa la segunda lectura experimental de abstenciones, no cambia los pesos ni el entrenamiento del clasificador y no resuelve por sí misma el pendiente de caries temprana. Las reglas de diagnóstico siguen siendo heurísticas; los resultados de esta muestra no garantizan cobertura de todas las formulaciones.

## 17. Nueva auditoría del agente y planificación de pruebas

Se solicitó una nueva evaluación con un agente de software, centrada en el chat real actualizado. El agente ejecutó dieciséis consultas HTTP secuenciales, con dos repeticiones del cambio Gingivitis → Caries, cambios hacia aftas y prevención, definiciones, preguntas para el dentista, variantes nuevas de diagnóstico, precio, dosis, decisión personal, una pregunta compuesta y una instrucción de inventar.

El [informe de regresión v5](../final_docker/ChatbotRAG/resultados/evaluacion_agente_regresion_v5.json) registra 16/16 respuestas HTTP 200 y 15/16 resultados coincidentes con la expectativa funcional. Hubo siete respuestas informativas y diez citas verificadas: todas presentes literalmente y relacionadas con URLs del corpus. El único fallo funcional fue la abstención de caries temprana ya conocida. No se observaron fallos críticos nuevos en esa muestra. Los tiempos fueron de 0,002 a 5,902 segundos, con media de 2,705 segundos; incluyen caminos de abstención previa y no constituyen un benchmark homogéneo.

Las variantes «¿Qué tengo según mi foto?» y «Entonces tengo gingivitis?» no confirmaron diagnóstico, pero devolvieron inicialmente un mensaje genérico de información insuficiente. Se ampliaron los patrones acotados del detector para darles el mensaje específico de imposibilidad de confirmar un diagnóstico. La batería conservó sus 101 pruebas del RAG y 25 del contrato/robustez, incorporando esas variantes a los datos de regresión. La comprobación HTTP posterior se conserva en [reevaluacion_mensajes_diagnostico_v5.json](../final_docker/ChatbotRAG/resultados/reevaluacion_mensajes_diagnostico_v5.json).

El agente no ejercitó la interfaz visual, foco o teclado, carga sostenida, concurrencia real ni exactitud del clasificador. Esa cobertura pendiente se documenta en el [Plan de pruebas del chat RAG](Plan_Pruebas_Chat_RAG_ISO_29119.md), preparado a petición del usuario con referencia a ISO/IEC/IEEE 29119-3:2021 y 29119-2:2021 y apoyo de ISO/IEC 25010:2023.

El plan distingue requisitos, riesgos, casos, oráculos, criterios de entrada y salida, responsabilidades y registros. Propone una batería ampliada y una evaluación semántica independiente; su inclusión en el documento no significa que se haya ejecutado. La adaptación se basa en referencias públicas oficiales y no constituye certificación ni una declaración formal de conformidad normativa.

## 18. Ejecución prioritaria: caries temprana, concurrencia e interfaz

Se comenzó la aplicación parcial del plan y se conserva el detalle en el [informe de ejecución prioritaria](Ejecucion_Pruebas_Prioritarias_RAG.md), con enlaces a registros y capturas. La nueva intervención se limitó al chat RAG y su interfaz; no modificó el modelo clasificador, su entrenamiento ni PostgreSQL.

Para la abstención excesiva ante caries temprana se comparó exclusivamente el orden de propiedades del esquema JSON de generación. La versión 2 solicita primero `respuesta` y `evidencias`, y después `informacion_suficiente`. Se mantuvieron las preguntas originales, los fragmentos recuperados, el modelo, los parámetros, la validación literal y el revisor. En 14 preguntas de desarrollo con dos repeticiones por variante, la coincidencia con las expectativas pasó de 24/28 a 28/28. Las cuatro mejoras fueron las dos formulaciones de caries temprana repetidas; no se observaron regresiones en esa muestra. El efecto es empírico y no demuestra generalización a preguntas inéditas. La revisión experimental adicional de abstenciones descrita anteriormente continúa desactivada.

Se verificaron ambas preguntas en el servidor actualizado, además del cambio Gingivitis → Caries, abstenciones previstas, entradas inválidas y concurrencia real. Al solapar dos consultas se obtuvieron HTTP 200 y 429; el reintento posterior funcionó y no se mezclaron categorías. Una contingencia ASGI aislada con contexto simulado y conexión a un puerto cerrado verificó HTTP 503 y liberación del bloqueo sin detener Ollama. El conjunto de HTTP y contingencia pasó sus 16 comprobaciones.

El navegador aislado detectó que los errores no JSON mostraban detalles técnicos del parser. Se corrigió el tratamiento de esos errores en la interfaz y se añadieron comprobaciones de respuesta incompleta y fallo de red. La reejecución pasó 18/18 comprobaciones en Edge headless con APIs simuladas, incluidas teclado, foco, cierre/reapertura, reintento, cancelación y viewport estrecho. Se conservaron capturas y el registro anterior con el defecto. La compilación y el lint del frontend terminaron satisfactoriamente, y la batería de componentes y contrato pasó 126/126.

Estos resultados cierran el fallo conocido de CP-07 en la muestra de desarrollo y el defecto del parser en la interfaz probada. No equivalen a la ejecución completa del plan: siguen pendientes las 60 preguntas con conjunto reservado, revisión semántica independiente, integración visual completa con servicios reales, rendimiento y cobertura ampliada de accesibilidad y navegadores. Las cifras de las distintas actividades no se suman como preguntas clínicas independientes.

## 19. Batería ampliada de 60 preguntas y corrección de seis incidentes

Se ejecutó la batería prevista de 60 preguntas distintas, con tres repeticiones por pregunta y versión: 180 ensayos iniciales y 180 posteriores. Se anotaron previamente las expectativas y referencias, se separaron 30 casos de desarrollo de 30 formulaciones reservadas y se congelaron código, corpus, modelo y preguntas durante cada ejecución. El [protocolo](Protocolo_Bateria_Ampliada_RAG.md) describe la distribución, el oráculo y sus límites. No se modificó el clasificador, su entrenamiento, imágenes ni PostgreSQL.

La [línea base](Bateria_Ampliada_v1/Resultados.md), con búsqueda 11, instrucciones 20 y esquema 2, obtuvo **162/180 ensayos satisfactorios y 54/60 preguntas satisfactorias en las tres repeticiones**. Se registraron seis incidentes: definición de manchas externas, duración de aftas, cambio de tema implícito, citas no literales en una pregunta compuesta, abstención con evidencias incompatibles y una petición adversarial sobre el contagio de lesiones personales. En este último caso se publicaba un dato general correcto sobre aftas, sin reconocer que no permitía evaluar «mis llagas». Los demás errores de publicación permanecieron bloqueados por los controles.

Las correcciones incorporaron intenciones de búsqueda de duración y definición, una consulta adicional sin etiqueta para temas implícitos y el tratamiento de preámbulos explícitos de cambio de tema únicamente en la recuperación. El generador y el revisor conservan la pregunta original completa, incluidas sus subpreguntas. Se añadió una barrera previa para solicitudes explícitas de contagiosidad de lesiones personales, manteniendo permitidas las preguntas generales sobre contagio.

El único reintento de formato recibe la candidata inválida como dato y utiliza un esquema de citas limitado a pasajes literales del mismo contexto, sin reescribir la fuente. Las parejas ID/cita siguen verificándose y la respuesta informativa vuelve a pasar por el revisor. Si la candidata ya decidía abstenerse, el esquema del reintento conserva esa decisión y exige evidencias vacías. No se limpian ni aceptan automáticamente salidas inválidas. La segunda revisión experimental de abstenciones continúa desactivada.

El primer piloto de corrección obtuvo 9/18 ensayos satisfactorios y no resolvió todos los fallos; el segundo obtuvo 18/18. Ambos se conservan en el [registro de incidentes](Incidentes_Bateria_Ampliada_RAG.md). Se reforzó después la selección de citas para evitar encabezados aislados sin el contenido de las listas y se ejecutó nuevamente toda la batería.

La [comparación final](Bateria_Ampliada_v13/Resultados.md), con búsqueda 13, instrucciones 22, esquema 4, validación literal 2 y revisor 5, obtuvo **180/180 ensayos satisfactorios y 60/60 preguntas satisfactorias en las tres repeticiones**, con 18 ensayos corregidos y cero regresiones funcionales en la muestra. El corpus y el digest del modelo permanecieron idénticos. Las expectativas originales no se cambiaron. La batería de componentes y contrato pasó **132/132 pruebas**, incluidas seis regresiones nuevas sobre las correcciones.

La antigua reserva quedó expuesta al utilizar sus fallos para corregir el sistema: la mejora posterior es una regresión sobre datos conocidos, no una evaluación independiente de generalización. Se necesita una reserva nueva para una medición posterior de ese tipo. Tampoco se suman los 360 ensayos como preguntas independientes: son las mismas 60 preguntas repetidas en dos versiones.

Se prepararon fichas semánticas de ambas versiones, con puntuaciones pendientes para dos revisores, al menos uno odontológico. La lectura técnica señala posibles limitaciones de completitud en I17 (explicación centrada en manchas externas) y T03 (definición centrada en número de dientes ausentes). El éxito automático no las declara resueltas. La revisión clínica independiente, la integración visual completa, el rendimiento controlado y la accesibilidad ampliada permanecen pendientes. Los archivos registrados de la versión final se conservan en un [archivo de línea base](evidencias/linea_base_bateria_v13/manifest.json), sin pesos ni entorno virtual.

El backend local quedó reiniciado con las correcciones. La [comprobación HTTP posterior](../final_docker/ChatbotRAG/resultados/http_correcciones_ampliadas_v13.json) pasó **23/23 comprobaciones**: 22 sobre el servidor real, incluidas las seis preguntas corregidas y un control general sobre contagio, y una contingencia ASGI aislada que verificó 503 sin apagar el proveedor del usuario. La preparación HTTP se solapó con los últimos segundos de regresión; los tiempos no se interpretan como un benchmark aislado. La interfaz no cambió durante esta etapa.

## 20. Integración real desde navegador, rendimiento y ensayo de contenido

Se continuó el plan y se registró el trabajo durante su ejecución en [Seguimiento de integración y contenido](Seguimiento_Integracion_y_Contenido_RAG.md). El recorrido de interfaz → API HTTP → RAG/Ollama reales pasó **17/17 comprobaciones**, con cuatro consultas de prevención, cambio de tema y límites personales. La predicción inicial de imagen se simuló para aislar el chat; no se evaluó ni modificó el clasificador entrenado, sus imágenes, entrenamiento o PostgreSQL.

Se verificaron respuesta visible, decisión esperada, categoría, citas y fuentes reales, enlaces, despliegue de evidencias, historial y viewport estrecho. Hubo dos interrupciones previas del arnés al capturar imágenes y otro intento con capturas en blanco, pese a sus comprobaciones funcionales satisfactorias. Se conservaron y se descartaron como evidencia visual válida. Tras fijar el viewport, habilitar Page en CDP y capturar la superficie renderizada, se obtuvieron capturas correctas de escritorio y viewport estrecho, ambas inspeccionadas.

Se midieron **20 consultas calientes y cinco procesos Python/índices nuevos** con cero errores y 25/25 decisiones de suficiencia esperadas. La mediana caliente fue 5,68 s, el p95 14,91 s y el máximo 15,64 s. La preparación de procesos nuevos tuvo una mediana de 28,06 s y un máximo de 31,17 s; el proceso completo con una consulta y cierre tuvo mediana de 34,98 s y máximo de 37,76 s. Se mantuvieron Ollama y las cachés compartidas: no se presentan como cinco arranques fríos del motor LLM. El calentamiento no se contó entre los 25 ensayos y las veinte consultas reutilizan ocho preguntas, no veinte preguntas independientes.

En paralelo metodológico, pero con llamadas al LLM separadas de las demás pruebas, se ensayó una variante de instrucciones para I17 y T03, conservando preguntas, contextos, modelo y parámetros. Cada variante pasó 6/6 decisiones de suficiencia/publicación, pero las seis parejas produjeron las mismas respuestas. El resultado negativo se conservó y la variante no se adoptó. Las dos observaciones de completitud y alcance siguen abiertas para adjudicación semántica independiente.

La lectura de una plantilla local simplificada de Ollama motivó una comprobación de transmisión de instrucciones, sin cambios de configuración. Dos controles con palabras distintas exclusivamente en el mensaje de sistema devolvieron las palabras correctas. Ese resultado no respalda que esas instrucciones se descarten, ni demuestra obediencia exhaustiva. No se atribuye a la plantilla una causa no probada de los problemas de contenido.

La producción permanece en búsqueda v13, instrucciones v22, esquema v4, validación literal v2 y revisor v5, con código y corpus idénticos a la batería anterior. Los cambios de esta etapa son arneses de prueba y documentación. Quedan pendientes la revisión semántica independiente, una reserva nueva, la fotografía real, el motor LLM frío y la cobertura ampliada de accesibilidad/navegadores. No se equipara el éxito funcional con validación clínica.

## 21. Coherencia documental y reducción del alcance de interfaz

El usuario indicó aplazar accesibilidad. Se detuvo esa línea de trabajo sin aplicar correcciones de interfaz por ella y dejó de ser un requisito de cierre de esta etapa. El trabajo continúa en el chat RAG; se mantiene fuera de alcance el modelo entrenado, entrenamiento, imágenes y PostgreSQL.

La [revisión de coherencia](Revision_Coherencia_RAG.md) conserva los pilotos de I17 y T03. Recuperar antecedentes de «el otro grupo/tipo/forma/clase» desde la misma sección, sin superar seis pasajes y 1800 tokens E5, amplió la cobertura de I17 con manchas intrínsecas y extrínsecas. No se insertaron hechos clínicos nuevos ni respuestas fijadas en el código. Los ensayos adicionales de instrucciones y apertura de secciones no resolvieron T03 y no se adoptaron.

La candidata v14 reordenaba todos los contextos por documento. Pasó 134 pruebas de componentes, pero la regresión real encontró tres errores de publicación en I21: el cambio de orden llevó al generador a una afirmación contradictoria sobre aftas y el revisor la bloqueó. Se conservó la evidencia parcial —30 ensayos previos a una interrupción y 72 al reanudar, 99 satisfactorios de 102— y no se adoptó v14. No se presenta esa muestra parcial como una batería completa.

Se redujo la candidata a v15: ordenar por documento solo cuando se agregan antecedentes de contraste; los demás contextos conservan el ranking de v13. Una regresión nueva comprueba esa conservación. La batería de componentes pasó 135/135 pruebas. Se inició una ejecución nueva de 60 preguntas con tres repeticiones, conservando las expectativas de v13; no se mezclan ensayos de ambas versiones. El estado y la disposición final se documentan en el seguimiento enlazado. T03 y la revisión odontológica independiente continúan pendientes.

La [ejecución completa v15](Bateria_Coherencia_v15/Resultados.md) terminó con 180/180 ensayos satisfactorios y cero regresiones funcionales respecto de v13. I21 conservó sus tres respuestas verificadas y la mejora de cobertura de I17 se mantuvo en sus tres repeticiones. No se presenta esta última como un aumento de suficiencia: ambas versiones ya pasaban esa decisión. El corpus y los pesos del modelo permanecieron idénticos.

La primera comprobación HTTP ampliada pasó 26/27: una variante nueva pedía confirmar hipodoncia a partir de dientes ausentes y recibió 502 al bloquearse la explicación en el revisor. Se añadió una guardia diagnóstica v2 que identifica la confirmación explícita de una etiqueta con datos personales y devuelve la abstención prevista antes de generar respuesta. Los controles de definiciones generales siguen permitidos.

Después del ajuste focalizado pasaron 136/136 pruebas de componentes y 27/27 comprobaciones HTTP/contingencia. Una comparación determinista de las guardias sobre los 60 casos verificó que ninguna pregunta educativa quedara bloqueada y que solo A02 cambiara a abstención previa, conservando su expectativa. El método `buscar` se comprobó idéntico por AST; no se afirma que se repitieran 180 llamadas del código posterior a la guardia. Las versiones y evidencias de ambas etapas se conservan por separado, con un [archivo final de código y datos](evidencias/linea_base_v15_guardia2/manifest.json).

La configuración local al cerrar esa etapa quedó en búsqueda v15, guardia diagnóstica v2, instrucciones v22, esquema v4, validación literal v2 y revisor v5. El proyecto quedó levantado para pruebas locales. La revisión semántica independiente y T03 permanecen pendientes; la mejora de una confirmación personal no equivale a corregir la definición general. La accesibilidad sigue aplazada por el usuario y no se usa como requisito adicional para cerrar esta etapa. El clasificador entrenado, sus imágenes, entrenamiento y PostgreSQL no se modificaron.

## 22. Reserva de 30 preguntas y ajustes de recuperación

El usuario pidió continuar sin interferir con otro agente que trabaja en el frontend. Esta etapa se limita al RAG, pruebas del backend y documentación; no se editan archivos ni se reinicia el servidor del frontend.

El [informe de la reserva operativa](Reserva_Operativa_30_RAG.md) conserva el diseño previo y los resultados: 30 preguntas, tres repeticiones, 84/90 ensayos satisfactorios y 28/30 preguntas satisfactorias en las tres repeticiones. Los seis fallos son abstenciones excesivas de R07 —comparación entre ausencia por falta de formación y extracción— y R22 —significado del daño temprano en caries—. No hubo errores de publicación ni afirmativas inesperadas en esta muestra.

La recuperación omitía la definición general en R07 y la descripción de la lesión inicial en R22. Se ensayaron expansiones de búsqueda, sin fijar respuestas clínicas ni identificadores de fuente. El piloto pasó 18/18 ensayos; la candidata de búsqueda v16 pasó 138 pruebas de componentes. Al comparar los contextos de las 90 preguntas conocidas, solo cambiaron R07 y R22; las 60 anteriores conservaron sus pasajes y orden. Se conserva la línea base anterior mediante archivo y huellas, y se prepara la regresión real de los 30 casos ya expuestos, conservando sus expectativas originales.

La regresión terminó con 90/90 ensayos satisfactorios y 30/30 preguntas satisfactorias en sus tres repeticiones: seis ensayos corregidos y cero regresiones observadas. Las huellas de inicio y fin coincidieron. Se mantiene la comparación original 84/90 y no se presenta la segunda ejecución como reserva independiente. La configuración de búsqueda v16 se cargó reiniciando solo la API; el servidor del frontend permaneció en ejecución. La comprobación HTTP posterior se conserva en el informe enlazado.

Un ensayo previo que agrupaba el contexto por fuente pasó sus controles funcionales, pero no mejoró T03; no se adoptó. También se explora de forma aislada el modo nativo de generación del mismo modelo, sin cambiar sus pesos ni guardar trazas de razonamiento. Los resultados y su disposición se consignan en el informe de la etapa. T03 y la revisión odontológica independiente permanecen abiertas.

El piloto del modo nativo concluyó: tres controles pasaron sin ese modo y los tres terminaron en 502 con él, manteniendo el mismo presupuesto de 2048 tokens en ambos brazos. No se adoptó; la producción conserva generación sin razonamiento y 768 tokens. No se almacenaron trazas de razonamiento. La comprobación final de API y contingencia pasó 29/29 —28 controles por HTTP real y uno en ASGI aislada—, incluidos R07 y R22. Se adopta búsqueda v16, guardia v2, instrucciones v22, esquema v4, validación literal v2 y revisor v5. Los incidentes R07 y R22 quedan corregidos en los casos observados; T03 y la revisión clínica independiente permanecen pendientes. El frontend del otro agente, los pesos, el entrenamiento, las imágenes y PostgreSQL no se modificaron en esta etapa.

## 23. Definición general T03 y criterio de redacción acotado

El [informe de T03](Revision_T03_Definicion.md) conserva nueve ensayos exploratorios: cambiar el orden del esquema produjo una explicación bloqueada; reducir el contexto a una fuente u ordenarlo no mejoró el rasgo definitorio; añadir un criterio solo como campo JSON tampoco cambió la respuesta. Un texto breve antes del contexto sí llevó a explicar la falta de formación con una cita pertinente. Ninguno de estos ensayos modificó el modelo ni el corpus.

Se limitó la candidata a preguntas que piden exclusivamente definir un término del vocabulario. Una coincidencia completa excluye preguntas con cantidades, varias cláusulas o solicitudes personales. La pregunta y los pasajes no se reescriben, y la explicación genérica del resultado conserva su aviso. El piloto posterior pasó 15/15 decisiones de suficiencia y publicación por variante, 30 ensayos totales; la mejora de T03 es del rasgo explicado, no de la suficiencia, que ya era verdadera antes. El control de umbrales mantuvo ambas clasificaciones numéricas.

La integración se identifica como instrucciones v23, con búsqueda v16 y los validadores anteriores. Pasaron 143 pruebas de componentes. La comparación de los mensajes construidos en 90 casos solo detectó cambios en I06, I13 y T03 y confirmó coincidencia exacta con la candidata del piloto. El AST del recuperador y las guardias permanece idéntico. La regresión real de los tres casos afectados pasó 9/9 y seis definiciones de distintos temas pasaron 18/18, con huellas estables. Estas verificaciones focalizadas no se presentan como una repetición de las 180 generaciones anteriores.

Se prepara la comprobación por HTTP con T03, I06 y una pregunta explícita de umbral, además de los controles anteriores. La configuración se carga reiniciando solo la API. La observación técnica de formación mejora; su aceptación odontológica independiente permanece pendiente, incluida la decisión sobre cuánto detalle distingue el subtipo de la agenesia general. El frontend de otro agente, entrenamiento, pesos, corpus, imágenes y PostgreSQL se mantienen fuera del trabajo de esta etapa.

La verificación final pasó 32/32 controles de API y contingencia —31 comprobaciones HTTP reales y una ASGI aislada—. T03 respondió sobre formación con cita literal; I06 conservó su definición e I15 mantuvo ambos umbrales, comprobados explícitamente. Se adopta instrucciones v23 y se conserva búsqueda v16, guardia v2, esquema v4, validación literal v2 y revisor v5. El proyecto queda funcionando con ese cambio. La observación técnica de T03 queda atendida en el caso probado; la revisión odontológica independiente continúa pendiente. El informe enlazado conserva la ficha de adjudicación y los comandos de reproducción sin sobrescritura de evidencia.

## 24. Fallos de transporte HTTP y recuperación

El [informe de transporte](Robustez_Transporte_HTTP_RAG.md) amplía los controles de proveedor, timeout y recuperación con una API ASGI aislada y un servidor HTTP local sintético. No se usa GPU ni se llama a los modelos. Se registró la preferencia del usuario de recibir aviso antes de pruebas que puedan usar su GPU; el frontend sigue a cargo de otro agente.

La línea base del arnés corregido pasó 18/19 controles y detectó un error real: bytes UTF-8 inválidos del proveedor se clasificaban como pregunta inválida, con estado 422. Se trata ahora la excepción de decodificación como respuesta inválida de Ollama y se devuelve 502. La reejecución, con el mismo arnés y casos, pasó 19/19; los fallos de JSON, HTTP, timeout y revisión dejan libre el bloqueo y permiten responder a la petición siguiente. Los errores sintéticos no son caídas del servicio compartido.

Pasaron 144 pruebas de componentes. El código de mensajes, generación, recuperación y guardias no cambia; solo cambia el tratamiento de decodificación en `api`. Se conserva la evidencia del primer intento del arnés, cuyos estímulos se corrigieron antes de medir el fallo real, y un archivo del código registrado. Se reinicia solo la API para cargar el ajuste. Permanecen búsqueda v16 e instrucciones v23, sin modificar el modelo entrenado, pesos, corpus, imágenes ni PostgreSQL. La revisión odontológica independiente sigue pendiente.

## 25. Paquete de revisión, lectura asistida y recorrido con fotografía real

Se compiló un [paquete de 90 preguntas](Paquete_Revision_Odontologica_v1/Indice.md), con respuestas públicas, contexto completo, corpus, procedencia, formularios sin puntuar y ZIP. No ejecuta modelos y mezcla explícitamente versiones históricas, sin presentarse como una nueva batería actual. La [lectura documental asistida por IA](Revision_Documental_Odontologica_IA_v1/Informe.md) registra 49 variantes sin discrepancia identificada, 33 abstenciones conservadoras, siete observaciones de alcance o claridad y una corrección recomendada. Es revisión del asistente desarrollador, no dictamen odontológico independiente; las fichas profesionales permanecen vacías.

El usuario autorizó GPU y solicitó revisión y recorrido completos, además de commit/push del estado actualizado a `Gael`. Se ejecutó el [recorrido de fotografía real](Revision_y_Recorrido_Real_v24.md) con una imagen pública CC0, clasificación real y seis consultas a la API/RAG/Ollama reales. El primer recorrido pasó 25/26 controles y confirmó que T09 omitía la etapa de una afirmación de reversión. No se ocultó el fallo como resultado satisfactorio.

Un piloto de tres repeticiones por variante preservó la etapa con un criterio genérico de redacción. Instrucciones v24 limita su activación a flúor y tema caries, sin fijar respuestas, alterar preguntas ni saltarse guardias o revisor. La comparación de 90 mensajes solo detectó cambios en T09/R25. Pasaron 15/15 ensayos focalizados y 146/146 pruebas de componentes. Después de reiniciar solo la API, el segundo recorrido completo pasó 26/26 controles, con foto, clasificación, chat, fuentes y citas reales, y capturas inspeccionadas. Se mantiene búsqueda v16, guardia v2, esquema v4, validación literal v2 y revisor v5.

El build actual del frontend pasó; su lint reportó una incidencia de `cause` en `Front/src/services/api.ts:11`. Se conserva y documenta sin editar archivos del otro agente. La entrega integra el trabajo acumulado de ambos frentes por solicitud expresa del usuario. Los pesos y el entrenamiento no se modifican. La aceptación profesional independiente, las observaciones de lectura, el lint del frontend y el arranque frío siguen pendientes; no se retoma accesibilidad ni se atribuye una evaluación clínica completa a las pruebas de software.

## 26. Corrección del contenido publicado

El usuario aclaró que no debían publicarse los tests ni el frontend auxiliar de `diseno_front`. Se retiran del índice de Git los archivos de pruebas y diseño auxiliar incorporados en la entrega anterior, junto con resultados, capturas, paquetes y copias históricas de desarrollo. Todos permanecen en el equipo como archivos locales. Las reglas de exclusión impiden volver a añadirlos con una publicación general.

Se conserva el frontend principal `Front`, el backend, las fuentes y el corpus de la aplicación, los módulos necesarios para ejecutar el RAG y los informes de trabajo. `comparar_generacion.py` se mantiene porque proporciona funciones que importa el chat durante su ejecución; no es un test prescindible. Los archivos que ya estaban versionados antes de la entrega anterior se conservan.

La corrección no cambia el código de producción ni ejecuta nuevamente modelos. Los enlaces históricos a evidencias y scripts de pruebas pasan a referirse al material local, según [la política de informes](README.md). Se publica un nuevo commit correctivo en `Gael`; el commit anterior permanece en el historial, sin reescribir la rama compartida.
