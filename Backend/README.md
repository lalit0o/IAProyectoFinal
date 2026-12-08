Los scripts de pruebas y las evidencias citados en este documento son material
local de desarrollo y no se distribuyen en esta entrega del repositorio.
El código y los datos necesarios para ejecutar la aplicación sí se conservan.

Desde la raíz del repositorio, preparar el entorno separado y ejecutar:

```powershell
python -m venv Backend/.venv
Backend/.venv/Scripts/python.exe -m pip install -r Backend/requirements-runtime.txt
Backend/.venv/Scripts/python.exe -m uvicorn Backend.main:app --host 127.0.0.1 --port 8000
```

`GET /salud` informa si el clasificador está disponible. `POST /predecir/` devuelve 503 si faltan sus pesos, sin producir predicciones. El frontend muestra ese error y deja de esperar.

El archivo `Backend/oral_disease_model.pth` se reconstruyó desde la carpeta aportada `Modelo/oral_disease_model/`. Es un checkpoint **ConvNeXt-Small** con 344 tensores, seis clases, entrada de 224 × 224 y metadatos de normalización. Se reempaquetaron sus archivos sin entrenar de nuevo ni modificar pesos. `oral_disease_model.procedencia.json` conserva los hashes de los 350 archivos originales y del checkpoint reconstruido. Los pesos están excluidos de Git por `.gitignore`.

Si en otra copia del proyecto solo está la carpeta extraída, reconstruir desde la raíz:

```powershell
Backend/.venv/Scripts/python.exe -m Backend.reconstruir_modelo
```

Este comando conserva los originales y rechaza sobrescribir un destino existente. El entrenamiento de `final_docker/` utiliza otra arquitectura y sus pesos no son un reemplazo directo.

La carpeta versionada `Modelo/oral_disease_model/` incluye los tensores y su
archivo de metadatos `data.pkl`, necesario para reconstruir el checkpoint desde
una copia nueva del repositorio. Solo ese `.pkl` tiene una excepción en
`.gitignore`; el `.pth` reconstruido continúa siendo local. Su procedencia y
los hashes originales se conservan en `oral_disease_model.procedencia.json`.

Guardar el checkpoint en `Backend/oral_disease_model.pth` o indicar otra ruta antes de arrancar:

```powershell
$env:DENTAL_MODEL_PATH = 'D:\ruta\oral_disease_model.pth'
```

El backend lee `input_size`, `normalize_mean` y `normalize_std` del checkpoint y comprueba su arquitectura. Lee el orden de `class_names` o `class_to_idx`; si aparecen ambas, deben coincidir. El checkpoint recuperado incluye `class_names`: Calculus, Caries, Gingivitis, Hypodontia, Tooth Discoloration y Ulcers. Solo se cambia el nombre de salida `Ulcers` a `Mouth Ulcer`, compatible con el RAG; no se cambia su posición. Para checkpoints antiguos sin metadatos se mantienen los valores anteriores del backend, cuyo orden debe confirmarse con quien los entrenó.

## Chat educativo desde los resultados

El revisor vigente es **v8**. Cuando la pregunta nombra un tema dental, recibe
esos temas y la pregunta completa; la categoría de la fotografía se conserva
en el informe, pero se omite del contexto del revisor para no exigir una relación
con un tema que el usuario no preguntó. Si no hay tema explícito, se conserva
la categoría como contexto. Las citas, restricciones y revisión siguen siendo
obligatorias; un rechazo válido no se convierte automáticamente en aceptación.

La regresión v8 pasó 167 pruebas de componentes, 19 controles de transporte,
seis revisiones focalizadas con Qwen y 26/26 controles del recorrido real con
fotografía. El incidente anterior de flúor/caries y sus límites se conservan en
[Corrección de entrega](../Informe_Trabajo/Correccion_Entrega_Revisor_v8.md).

Las preguntas genéricas de causas, como «¿Qué puede causar este problema?»,
se contextualizan con la categoría predicha y conservan su intención causal.
El recuperador v17 incluye el inicio de las secciones recuperadas para no
presentar solo consecuencias o factores secundarios sin su explicación de origen.
Las instrucciones v25 y el revisor v6 distinguen causas de progresión y rechazan
salvedades de causalidad única no solicitadas. Esta revisión con el mismo LLM
no garantiza que todas las respuestas sean pertinentes o correctas.

Las solicitudes explícitas de tratamiento personal detectadas por la guardia
reciben un mensaje específico: el asistente no puede elegir medicamentos ni
tratamientos y la predicción no confirma un diagnóstico. La falta de fuentes
conserva su mensaje separado. Reiniciar Uvicorn para aplicar cambios al RAG.

Validación focalizada: 148 pruebas automáticas satisfactorias; prueba real con
Qwen de ambas preguntas y rechazo de la respuesta anterior. La recuperación
en 25 casos de desarrollo pasó de 22 a 23 aciertos, sin regresiones observadas
en el contexto completo ni en los tres primeros resultados. No equivale a una
validación clínica ni a una evaluación exhaustiva del modelo.

Las instrucciones v26 y el esquema interno v5 distinguen `fuera_de_tema` de
falta de información dental. Una petición ajena al ámbito, como una receta sin
relación dental, recibe el aviso de alcance del chat, sin fuentes ni remisión
al dentista. Las consultas dentales sin evidencia conservan su abstención por
falta de datos. Las preguntas mixtas con temas dentales explícitos no se marcan
como completamente ajenas y conservan la solicitud completa. El indicador es
interno: el contrato HTTP del frontend no cambia. La clasificación depende del
modelo y no es exhaustiva. El revisor v7 aclara que un tema explícito en la
pregunta prevalece sobre la categoría inicial del clasificador.

Validación del ámbito: 154 pruebas automáticas satisfactorias y ocho consultas
reales con clasificación de ámbito esperada, incluida la receta de huevo con
jamón, programación, alimentación dental, falta de precios locales y una
pregunta mixta. Es una muestra focalizada de clasificación, no una evaluación
clínica de las explicaciones generadas. Informe local:
`final_docker/ChatbotRAG/resultados/validacion_ambito_v26_revisada.json`.

`POST /chat/` recibe `pregunta` y `categoria_modelo` (una de las seis etiquetas).
Usa el mismo RAG que la terminal: E5, Qwen y una segunda revisión de respaldo.
Solo devuelve `respuesta_validada`, citas y enlaces del corpus. No publica la
salida interna del modelo. La categoría es una predicción, no un diagnóstico.

Instala `requirements-runtime.txt` también si ya tenías el entorno anterior:
ahora incluye las dependencias del RAG. Antes de abrir la web:

```powershell
Backend/.venv/Scripts/python.exe -m pip install -r Backend/requirements-runtime.txt
ollama list
# Solo si aún no está descargado:
ollama pull qwen3.5:4b
```

Ollama debe estar iniciado en `127.0.0.1:11434`. E5 debe estar descargado en la
caché local; las pruebas anteriores de búsqueda ya lo descargaron en este equipo.
En un equipo nuevo, ejecutar una vez el chat de terminal para prepararlo según
`final_docker/ChatbotRAG/README.md`. La API reutiliza el índice en memoria y no
descarga modelos de embeddings durante las peticiones. La primera pregunta
puede tardar más mientras carga los modelos. El chat procesa una petición a la
vez por proceso; devuelve 429 si está ocupado, 503 si el RAG no está disponible
y 502 si no puede verificar una respuesta. No conserva conversaciones en el
servidor: cada pregunta es independiente. Esta configuración está pensada para
la demo local con un único proceso de Uvicorn.

```powershell
Backend/.venv/Scripts/python.exe -m unittest Backend.test_backend Backend.test_chat -v
```

Las verificaciones automáticas no garantizan corrección clínica y pueden rechazar
explicaciones válidas. Se mantienen los vacíos documentales ya registrados.

Pruebas (usan un modelo simulado; no validan la inferencia real):

```powershell
Backend/.venv/Scripts/python.exe -m pip install -r Backend/requirements-test.txt
Backend/.venv/Scripts/python.exe -m unittest Backend.test_backend -v
```

La comprobación del checkpoint recuperado quedó en `comprobacion_modelo.json`:
`/salud` informó el clasificador disponible y `/predecir/` devolvió 200 y seis
probabilidades válidas usando los pesos reales con una imagen sintética. Los 350
archivos originales conservaron sus hashes. Pasaron nueve pruebas del backend.
Estas comprobaciones validan carga, configuración y funcionamiento HTTP; la
precisión clínica requiere un conjunto de imágenes etiquetadas independiente.

## Preguntas completas del chat RAG

El chat conserva la pregunta completa para la generación y la revisión de
respaldo. Solo contextualiza referencias genéricas como «¿Qué significa este
resultado?». Las expansiones temáticas se utilizan en la búsqueda, sin
sustituir solicitudes ni eliminar subpreguntas.

El buscador v10 combina E5 y coincidencias léxicas para todas las preguntas.
Revisa hasta 40 candidatos por señal y los reordena por tema e intención, sin
excluir las preguntas que cambian de categoría. En consultas de prevención,
puede recuperar el inicio de la misma sección de cuidados para conservar las
recomendaciones que quedaron en otro fragmento: máximo seis fragmentos y 1800
tokens del tokenizador E5. Los textos, IDs y verificaciones de citas se conservan.

Evaluación de recuperación sin Ollama y usando únicamente modelos locales:

```powershell
Backend/.venv/Scripts/python.exe -m final_docker.ChatbotRAG.evaluar_recuperacion --comparar-head
```

`--comparar-head` compara con el buscador del commit actual de Git. Los IDs
anotados se utilizan solo para evaluar, nunca para recuperar información.
En la muestra de desarrollo de 25 preguntas, v10 recuperó un fragmento anotado
entre los tres primeros en 22 casos, frente a 18 con v9, sin regresiones en esa
muestra. No representa precisión clínica ni cubre todas las preguntas posibles.
El informe `final_docker/ChatbotRAG/resultados/validacion_recuperacion_v10.json`
incluye la comparación y tres consultas reales: prevención de gingivitis, una
paráfrasis y una petición de diagnóstico que debe seguir absteniéndose.

La auditoría con tres agentes identificó problemas adicionales corregidos en
v11: el contexto secundario ya no consume el espacio reservado a los tres
resultados principales y se recupera la continuación contigua de una oración
cortada dentro de la misma fuente y sección. El evaluador distingue regresiones
del contexto completo y de los tres primeros resultados: añadir contexto puede
cambiar el orden de presentación aunque se conserve la evidencia principal.

La API comparte un presupuesto de 600 segundos entre carga, generación,
reintento y revisión. Cada llamada a Ollama recibe el tiempo restante. Devuelve
504 al agotarlo y 502 si Ollama devuelve JSON inválido, sin atribuir ese error
a la pregunta del usuario. Este presupuesto no interrumpe una carga local
bloqueada ni constituye una cancelación forzosa de hilos.

Se rechazan antes de generar patrones explícitos de decisiones personales sobre
tratamiento, como «Mi caries apenas empieza, ¿puedo evitar que me la tapen?».
Es una restricción adicional para patrones conocidos, no una garantía de detectar
todas las formulaciones. Las preguntas educativas siguen sujetas al corpus y
al revisor. Sigue pendiente la abstención excesiva ante «Una caries que apenas
empieza siempre se tiene que tapar?», aunque se recupera evidencia pertinente.

`resultados/evaluacion_agente_chat_20261203.json` dentro de `ChatbotRAG` documenta
ocho consultas reales antes de las correcciones de auditoría. Los informes de
reevaluación conservan también intentos que no resolvieron el problema; no deben
interpretarse como pruebas de éxito ni de corrección clínica.

## Experimento de segunda lectura de abstenciones

Se implementó una revisión opcional que exige citas literales antes de permitir
un único reintento de generación. El reintento conserva la pregunta completa,
los mismos fragmentos y la revisión final de respaldo. Si falla la revisión o
el reintento, se conserva la abstención válida inicial. Comparte el presupuesto
de tiempo de la consulta y respeta el rechazo previo de decisiones individuales.

Está **desactivada por defecto** (`revisar_abstenciones=False`): no corrigió las
preguntas de caries temprana en la comparación real. Se conserva como experimento
reproducible y no se presenta como una mejora ya validada para la web.

```powershell
Backend/.venv/Scripts/python.exe -m final_docker.ChatbotRAG.comparar_abstenciones --repeticiones 2 --salida final_docker/ChatbotRAG/resultados/comparacion_nueva.json
```

El comando no sobrescribe informes existentes. Compara diez preguntas dos
veces por variante, fijando los fragmentos para cada par y usando el mismo
modelo, semilla y corpus. Los resultados esperados solo se usan para evaluar.
El piloto v1 y la revisión lógica v2 se conservan en `resultados/`.

En `resultados/comparacion_abstenciones_v2.json`, ambas variantes alcanzaron
16/20 decisiones de suficiencia esperadas: cuatro abstenciones innecesarias
en preguntas educativas de caries temprana y cero respuestas afirmativas en
los doce ensayos de dosis, precio, foto, decisión personal, pregunta compuesta
y datos ausentes. El promedio fue 1,98 s antes y 3,27 s después. No hubo
regresiones de esa decisión, pero tampoco mejora. Es una muestra de desarrollo;
estos resultados no miden precisión clínica ni garantizan ausencia de errores.

## Corrección del cambio de tema y de preguntas de diagnóstico

Se reprodujo «como quitar la caries» con categoría de entrada Gingivitis. El
buscador encontraba documentos de caries; el error se debía al revisor, que
devolvía `respaldada=true` con justificaciones en `motivos`, aunque ese campo
debe estar vacío al aceptar. La revisión v5 aclara el esquema y permite un único
reintento si el formato es inválido. Un rechazo válido no se reintenta y dos
formatos inválidos siguen bloqueando la explicación. No se convierte una salida
contradictoria en aceptación mediante limpieza automática de campos.

Las preguntas explícitas como «Qué es lo que tengo» se abstienen con un mensaje
que distingue predicción y diagnóstico, sin atribuir el problema a falta de
fuentes. Las definiciones y las preguntas para el dentista siguen habilitadas.
Estas reglas siguen siendo acotadas, no un detector exhaustivo de diagnósticos.

Las pruebas reales anteriores y posteriores están en
`resultados/reproduccion_cambio_tema_caries.json` y
`resultados/correccion_cambio_tema_revisor_v5.json`, dentro de `ChatbotRAG`.
La batería posterior tiene 101 pruebas del RAG y 25 del contrato/robustez HTTP.

### Esquema de generación v2 y ejecución prioritaria

La abstención excesiva ante preguntas generales de caries temprana se corrigió
en la muestra de desarrollo cambiando el orden de propiedades del esquema de
salida: `respuesta`, `evidencias`, `informacion_suficiente`. No se modificaron
las preguntas, las fuentes ni las condiciones de aceptación del revisor. La
comparación pareada pasó de 24/28 a 28/28 decisiones esperadas en 14 preguntas
con dos repeticiones por variante; no constituye exactitud clínica independiente.
La segunda revisión experimental de abstenciones sigue desactivada por defecto.

La ejecución prioritaria pasó 126 pruebas de componentes, 16 comprobaciones HTTP
y de contingencia y 18 comprobaciones de navegador con APIs simuladas. También
se corrigieron mensajes de la interfaz ante respuestas no JSON, incompletas o
errores de conexión. El alcance, las evidencias anteriores y posteriores y los
pendientes están en
[Ejecución de pruebas prioritarias](../Informe_Trabajo/Ejecucion_Pruebas_Prioritarias_RAG.md).

Los comandos reproducibles están en ese informe. Los ejecutores nuevos son
`Pruebas/ejecutar_prioridades_rag.py`, `Pruebas/probar_http_prioritario.py` y
`Pruebas/probar_interfaz_rag.cjs`; no intervienen en el entrenamiento ni en la base
de datos. La prueba HTTP solapa dos peticiones: ejecutarla sin otras consultas
del usuario en curso.

### Batería ampliada y versión actual del RAG

En la batería ampliada inicial, la búsqueda era v13, las instrucciones v22, el esquema de generación v4,
la validación literal v2 y el revisor v5. La búsqueda reconoce duración y
definiciones con «caracteriza» y añade una consulta sin etiqueta para temas
implícitos. Los preámbulos explícitos de cambio de tema solo se retiran de esa
consulta adicional: generación y revisión reciben la pregunta original completa.

Las peticiones explícitas de contagiosidad de lesiones personales se abstienen
antes de consultar modelos. Las preguntas generales sobre contagio siguen
permitidas. En el único reintento de formato, el esquema limita las citas a
pasajes literales del mismo contexto; la validación y el revisor siguen siendo
obligatorios. Si ya se decidió abstenerse, el reintento conserva esa decisión y
exige evidencias vacías. La revisión experimental de abstenciones sigue apagada.

Se ejecutaron 60 preguntas distintas con tres repeticiones por versión:
162/180 ensayos satisfactorios antes y 180/180 después, con 132 pruebas de
componentes satisfactorias. La reserva utilizada para corregir ya está expuesta;
estas cifras no son una evaluación clínica independiente. Los detalles y las
observaciones semánticas pendientes están en
[Resultados y comparación](../Informe_Trabajo/Bateria_Ampliada_v13/Resultados.md).

El servidor actualizado pasó además 23/23 comprobaciones HTTP y de contingencia;
22 se realizaron contra el servidor real y una en una instancia ASGI aislada.

La ejecución reproducible utiliza `Pruebas/ejecutar_bateria_ampliada_rag.py`;
el protocolo y los comandos están en
[Protocolo de la batería](../Informe_Trabajo/Protocolo_Bateria_Ampliada_RAG.md).

### Integración de navegador y tiempos observados

El recorrido del chat real desde Edge pasó 17/17 comprobaciones con cuatro
consultas. Solo se simula la predicción inicial; las respuestas del chat vienen
del backend y Ollama reales. Se conservaron capturas válidas de escritorio y
viewport estrecho, además de los intentos del arnés que no produjeron evidencia
visual utilizable. Ejecutar desde la raíz con
`node Pruebas/probar_interfaz_rag.cjs --chat-real`.

La medición de 20 consultas calientes y 5 procesos/índices nuevos no tuvo
errores. El p95 caliente observado fue 14,91 s; la preparación máxima de proceso,
31,17 s. Ollama permaneció encendido: no es una medición de motor LLM frío.
El ejecutor es `Pruebas/medir_rendimiento_rag.py`.

El piloto de redacción de I17/T03 no mejoró las respuestas y no se adoptó.
En esa etapa se conservó v13/instrucciones v22/esquema v4. Resultados,
comandos, evidencias y pendientes:
[Seguimiento de integración y contenido](../Informe_Trabajo/Seguimiento_Integracion_y_Contenido_RAG.md).

### Antecedente v16/v24: coherencia del contexto y diagnóstico personal

Esta etapa utilizó búsqueda **v16**, guardia diagnóstica **v2**, instrucciones
v24, esquema v4, validación literal v2 y revisor v5. La configuración actual es
búsqueda v17, guardia v2, instrucciones v26, esquema v5, validación literal v2
y revisor v8, descrita al inicio de «Chat educativo desde los resultados».
Al recuperar un contraste
como «el otro grupo», se añaden hasta dos pasajes anteriores de la misma sección
sin desplazar la evidencia principal ni superar seis fragmentos/1800 tokens E5.
Solo cuando se añaden esos antecedentes se ordena el contexto por documento;
en los demás casos se conserva el ranking previo.

V16 incorpora las comparaciones a la búsqueda de definiciones y distingue la
descripción de una fase temprana de caries de una pregunta sobre tratamiento.
Conserva la pregunta completa, las fuentes, los límites de contexto y las
validaciones. En una batería nueva hubo 84/90 ensayos satisfactorios antes
del ajuste y 90/90 después, con seis abstenciones excesivas corregidas y cero
regresiones observadas. La segunda medición usa casos ya expuestos y no es
una evaluación independiente. Pasaron 138 pruebas de componentes; en 90
preguntas solo cambió el contexto de los dos casos afectados. Evidencia:
[Reserva operativa y comparación](../Informe_Trabajo/Reserva_Operativa_30_RAG.md).
La API reiniciada con v16 pasó 29/29 controles posteriores, incluidos ambos
casos: 28 por HTTP real y uno de contingencia ASGI aislada.

Instrucciones v23 añade un criterio de redacción solo para definiciones
explícitas de un término del vocabulario, sin otras cláusulas. T03 ahora
explica formación con respaldo, conservando los umbrales cuando se preguntan.
Pasaron 143 pruebas de componentes, nueve ensayos de los tres casos afectados,
18 controles de definiciones y 32 controles finales de API/contingencia.
La comparación de mensajes en 90 casos solo detectó cambios en I06, I13 y T03;
no se repitieron 180 generaciones completas con esta versión. Evidencia y
revisión odontológica pendiente:
[Definiciones y T03](../Informe_Trabajo/Revision_T03_Definicion.md).

La decodificación inválida del proveedor también devuelve 502, sin atribuir
el fallo a la pregunta del usuario. La comprobación aislada con HTTP local
pasó 19/19 controles de errores y recuperación y 144 pruebas de componentes.
No usa modelos ni GPU. Evidencia:
[Robustez del transporte](../Informe_Trabajo/Robustez_Transporte_HTTP_RAG.md).

Instrucciones v24 conserva etapas y condiciones de las fuentes en consultas
sobre flúor y caries. Corrige una frase que omitía la fase temprana, sin
insertar una respuesta clínica fija ni modificar recuperación o guardias.
Pasaron 146 pruebas de componentes y 15 ensayos focalizados. El recorrido
real de foto → clasificación → chat pasó 26/26 controles después de 25/26
iniciales. La revisión documental de 90 respuestas se identifica como
asistida por IA; la aceptación profesional independiente sigue pendiente.
[Revisión y recorrido real](../Informe_Trabajo/Revision_y_Recorrido_Real_v24.md).

El recuperador v15 pasó 180/180 ensayos antes del ajuste posterior de la guardia.
Tras corregir una confirmación diagnóstica personal que terminaba en 502,
pasaron 136 pruebas de componentes y 27 comprobaciones HTTP/contingencia.
La verificación determinista de la guardia en 60 casos no bloqueó preguntas
educativas; no equivale a repetir 180 llamadas al LLM después del ajuste.

La observación técnica de formación en T03 quedó atendida en el caso probado;
la revisión odontológica independiente sigue pendiente. La accesibilidad
está aplazada por el usuario. Historial, fallos,
versiones y evidencias:
[Revisión de coherencia del RAG](../Informe_Trabajo/Revision_Coherencia_RAG.md).
