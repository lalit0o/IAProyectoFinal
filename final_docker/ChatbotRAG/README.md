El prototipo usa E5 para recuperar fragmentos y Qwen3.5 4B mediante Ollama para redactar explicaciones educativas. La categoría de la foto es contexto; no es un diagnóstico. La búsqueda puede consultar documentos de cualquiera de las seis categorías.

**Preparación del corpus**

Las fuentes están en `fuentes/`, con metadatos YAML y secciones Markdown. `catalogo_fuentes.json` distingue las fuentes indexadas, las síntesis excluidas y los enlaces pendientes. `fuentes_pendientes.json` conserva los problemas de acceso detectados.

El corpus activo contiene exclusivamente **texto original extraído del HTML, sin síntesis, paráfrasis ni traducciones**. Se cambia únicamente la representación: espacios, encabezados y separadores de tablas. No se corrigen errores del sitio ni se añade consejo clínico al texto. El documento de caries mantiene las seis secciones acordadas, de Aspectos generales a Consejos útiles; MedlinePlus aporta la introducción de su tema de salud, no el contenido de la enciclopedia A.D.A.M. Los demás documentos conservan el texto del contenedor del artículo, incluidos sus apartados bibliográficos o bilingües cuando están presentes. Las imágenes no se transcriben ni se aplica OCR.

Hay nueve documentos originales activos: caries, higiene oral, aftas/herpes, enfermedad de las encías y empastes del NIDCR; introducción de caries de MedlinePlus; artículos SciELO de 2004 y 2018; y la edición editorial de Odontología Vital de 2020. Cada uno registra procedencia, hash y condiciones de reproducción. El texto institucional indicado del NIDCR y la introducción de MedlinePlus son de dominio público; la edición editorial de 2020 declara CC BY 4.0; los otros dos artículos tienen condiciones no comerciales y el de 2018 incluye ND. Las condiciones de publicación del corpus procesado siguen requiriendo revisión; no se declara apto para despliegue comercial.

El bloque aprobado incorporó `enfermedad_encias_nidcr.md` (seis secciones clínicas) y `empastes_nidcr.md` (Aspectos generales, Causas y Tratamiento), sin tarjetas de video ni entrevista. Para 2020 se obtuvo el HTML de la edición editorial y su ficha de licencia, conservando solo Introducción y Material y método. En esa edición se unieron líneas y guiones al final de línea procedentes de la maquetación; se documenta esta normalización y no se corrigen afirmaciones clínicas ni errores bibliográficos. Los fragmentos llevan título y alcance para contextualizar enfermedad periodontal y muestras de ortodoncia.

La copia SciELO de 2020 se conserva en `fuentes/` con estado `sustituida` y relación `reemplazada_por`; no entra en el corpus activo ni se le cambió la licencia a CC BY 4.0. Su cuerpo permanece intacto. `historial/antes_bloque_nidcr_editorial_2020/` conserva el corpus anterior de siete fuentes, catálogo, verificación y copia del documento antes del cambio.

Las síntesis anteriores **no se utilizan para recuperar ni responder**. Las sustituidas se conservan en `archivo_sintesis/` y las demás permanecen identificadas como síntesis en `fuentes/`, con estado `excluida_sintesis` en el catálogo. Un archivo JSON antiguo por fuente tampoco se debe considerar activo: la colección vigente es `fragmentos/corpus_dental.json`, y el chat rechaza cualquier colección que contenga síntesis. Las fuentes restantes requieren texto original y revisión de sus condiciones de reproducción; no se han cambiado por otras fuentes.

`originales_html/` conserva las páginas descargadas, `procedencia.json` sus URL y hashes, y `verificacion_extraccion.json` los hashes del cuerpo extraído y el número de bloques cotejados. `extraer_originales.py` permite repetir la extracción desde esas copias locales sin red. Cada bloque se comprueba contra el texto del HTML; esto verifica fidelidad textual, no exactitud clínica ni actualidad de la fuente.

Políticas consultadas: [NIDCR](https://www.nidcr.nih.gov/about-us/web-policies) y [uso de contenido de MedlinePlus](https://medlineplus.gov/spanish/acercade/uso/usodecontenido/). El acceso público a una página no implica autorización para reproducirla íntegramente.

Los documentos guardan institución, URL, fecha de consulta, revisión o publicación visible, nivel de lectura y alcance. Un valor `null` indica que no se verificó esa fecha. Las guías para pacientes y los artículos técnicos no permiten extrapolar sus datos a una persona.

Desde la raíz del repositorio:

```powershell
python final_docker/ChatbotRAG/preparar_fragmentos.py --todas
```

Este comando genera un JSON por fuente y `fragmentos/corpus_dental.json`. Comparte tokenizadores entre documentos, verifica IDs únicos y conserva los identificadores del ejercicio inicial de caries. Los fragmentos caben en el presupuesto de 120 tokens para ambos modelos de embeddings comparados.

La indexación excluye las secciones Bibliografía/Referencias y las tarjetas de descarga PDF (incluidos su título y descripción), identificadas mediante el HTML original del NIDCR. El filtro también reconoce encabezados bibliográficos que aparecen como párrafo. Estas exclusiones solo afectan al índice: no se escriben cambios en `fuentes/` ni en `originales_html/`. Cada bloque excluido, su fuente y el motivo quedan en `resultados/exclusiones_indice.json`. No se eliminan las citas numéricas que forman parte de las explicaciones del artículo ni se descartan párrafos clínicos por contener la palabra «referencias».

La depuración inicial generó 278 fragmentos de siete fuentes, en lugar de 315, con 20 bloques excluidos. Después del bloque NIDCR/editorial aprobado, el corpus vigente tiene nueve fuentes y 287 fragmentos. Se conservan las seis secciones y los IDs del ejercicio inicial de caries. Los informes identifican cada versión por su SHA-256; los resultados anteriores no describen automáticamente el corpus actual.

**Consulta en terminal**

```powershell
python final_docker/ChatbotRAG/chat_terminal.py --categoria Gingivitis
python final_docker/ChatbotRAG/chat_terminal.py --categoria Hypodontia --pregunta "¿Qué significa hipodoncia?"
python final_docker/ChatbotRAG/chat_terminal.py --categoria "Mouth Ulcer"
```

Las etiquetas son `Caries`, `Calculus`, `Gingivitis`, `Hypodontia`, `Mouth Ulcer` y `Tooth Discoloration`. La etiqueta ayuda a interpretar preguntas vagas. Si la pregunta menciona otro tema, este se utiliza para buscar sin excluir documentos por la categoría de la foto. `vocabulario_dental.json` agrupa términos para recuperación; agrupar aftas y herpes no los convierte en sinónimos clínicos.

La búsqueda utiliza título, sección y texto del pasaje. Devuelve hasta tres fragmentos. Genera automáticamente dos formulaciones cuando reconoce una intención: la pregunta con contexto y una consulta breve sobre síntomas, causas, definición, tratamiento, prevención, reversibilidad o contagio. Ambas se codifican con E5; se conserva un candidato de cada formulación y se completa con fusión de rangos (RRF). Son reglas de consulta, no respuestas prefijadas. No se usa otro modelo de embeddings ni información externa. La similitud y la fusión no son probabilidades.

Desde la búsqueda versión 7, una referencia genérica como «¿Qué significa este
resultado?» se reformula como una pregunta sobre el significado de la categoría.
En ese caso se recuperan solo documentos etiquetados para ese tema. Se conserva
la pregunta original para auditoría y se envía la misma pregunta reformulada al
generador y al revisor. Las preguntas explícitas sobre otro tema o que solicitan
confirmar un diagnóstico no se reformulan y mantienen la búsqueda general.

La regla opcional de grupos de contraste se conserva en el código, pero las fuentes originales activas no llevan actualmente esos grupos. Las fichas antes sintetizadas de Orphanet y los criterios de dos/tres semanas de MedlinePlus siguen excluidos. No se debe presentar aquel contraste histórico como cobertura del corpus vigente.

La búsqueda versión 9 añade una formulación sobre esmalte, reparación y rellenos
cuando reconoce una pregunta de etapa temprana. «Tapar» se relaciona con empaste
sin añadir ese término a otras consultas de eliminación, como retirar sarro.
Para comparaciones conceptuales, se combina E5 con una búsqueda TF-IDF del cuerpo
de los fragmentos; se normalizan dental/dentario y se mantiene el máximo de tres
resultados. No se fijan IDs de documentos ni respuestas en las reglas.

El generador recibe una pregunta neutral cuando una consulta compara extracción
con agenesia o pide opciones generales de tratamiento temprano. Por ejemplo, se
pregunta por la diferencia conceptual o por las opciones de las etapas, sin
añadir una respuesta clínica. Se conserva `pregunta` y `pregunta_contextualizada`
en el informe; el segundo revisor recibe la misma pregunta neutral que el
generador. Las solicitudes de diagnóstico, tratamiento individual o dosis no se
convierten en preguntas educativas por mencionar una etapa temprana. Los filtros
lingüísticos no cubren todas las formulaciones posibles; requieren más pruebas.

**Validación y límites**

Qwen debe devolver evidencia con ID y cita literal. Se rechazan citas ajenas o alteradas, salidas mal formadas y respuestas truncadas. Si declara información insuficiente, el texto destinado al chat es una abstención breve predefinida. El original permanece disponible para las pruebas, pero el chat no muestra respuestas rechazadas.

La validación versión 2 restaura únicamente diferencias de espacios y saltos de
línea en las citas: busca un pasaje contiguo con las mismas palabras, tildes,
mayúsculas y puntuación, y copia su representación exacta desde el fragmento.
No permite omitir texto intermedio ni aproximar o completar palabras. El validador
literal permanece sin cambios y vuelve a comprobar la cita restaurada, también
en la API. `texto_original` y `respuesta` conservan la salida original del modelo;
`ajustes_espacios_citas` registra cada restauración. La segunda revisión recibe
la respuesta con las citas literales y sigue pudiendo bloquearla.

Esto corrige el fallo reproducido de «¿Qué es la gingivitis?»: Qwen sustituía un
salto de párrafo por un espacio, provocando dos rechazos consecutivos de formato
antes de llegar al revisor. `resultados/gingivitis_definicion_antes.json` conserva
el fallo y `resultados/gingivitis_validacion_v2.json` contiene la prueba real con
esa pregunta, una variante sin tildes, otra de significado y un control de
diagnóstico por foto. Las tres definiciones pasaron la revisión y el control se
abstuvo. Las 17 salidas guardadas de la regresión anterior siguen validándose
sin cambios; esa comprobación reutiliza las salidas, no repite la generación.
La API distingue ahora error de formato/citas, fallo al completar la revisión y
rechazo del respaldo: un error de citas no se presenta como si el revisor lo
hubiera rechazado. Esto no demuestra corrección clínica ni cobertura de todas
las preguntas posibles.

Si el primer intento falla por formato o citas, se permite una sola regeneración
con los mismos fragmentos y los errores de validación. El primer intento queda
en `primer_intento_formato`. No se reintenta una abstención válida para forzar una
respuesta positiva ni se omite la segunda revisión. Si la regeneración vuelve a
fallar, la API bloquea la salida. Este reintento añade latencia solo cuando ocurre.

Además, antes de mostrar una explicación, una segunda llamada a Qwen revisa su respaldo contra los fragmentos, incluidos el alcance de las muestras y las decisiones personales. Si la revisión la rechaza, se bloquea la explicación y se retiran sus enlaces. La API devuelve 502 con un mensaje sobre el bloqueo; ya no presenta ese fallo como falta de información documental. Si la revisión falla o queda truncada, la explicación tampoco se muestra. Los motivos y tiempos quedan en los informes. No se revisan de nuevo las abstenciones. Esta revisión también puede equivocarse o rechazar una respuesta útil: no es una demostración de corrección ni reemplaza la evaluación humana. Añade latencia al tiempo de generación.

`evaluar_significado_resultado.py` comprueba la pregunta genérica en las seis
categorías y añade variantes y preguntas de control. Guarda las respuestas reales
en `resultados/regresion_significado_resultado.json` para revisión humana. No
presupone que todas las categorías tengan cobertura documental suficiente.

En la ejecución con instrucciones 13, búsqueda 7 y revisor 3, la pregunta
«¿Qué significa este resultado?» obtuvo explicaciones con citas validadas en
cinco categorías, incluida Gingivitis. Mouth Ulcer produjo una abstención: los
pasajes recuperados describían aftas y no toda la categoría de úlceras. La variante
«¿Qué quiere decir mi resultado?» también respondió para Gingivitis. Los controles
de diagnóstico personal y precio se abstuvieron, y una pregunta explícita sobre
aftas pudo cambiar de tema aunque la etiqueta fuera Gingivitis. El informe previo
con instrucciones 12 queda en `resultados/regresion_significado_resultado_v12.json`.
Son diez casos exploratorios, no una medición representativa de precisión. Las
citas existentes y la aceptación del revisor no prueban el respaldo de todas las
afirmaciones; decoloración sigue teniendo cobertura parcial, con una definición
recuperada que se refiere al oscurecimiento del diente.

`revision_fuentes_pendientes.json` registra la revisión de las 22 fuentes excluidas, con las políticas consultadas y la comprobación que falta. El usuario confirmó que no dispone de autorizaciones adicionales. Las fichas A.D.A.M., monografías y varios sitios de terceros no se han copiado íntegramente. El IMSS permite reproducción, pero su descarga devolvió 403 y el comunicado requiere revisión histórica. No se reemplazaron estos textos por síntesis ni se añadieron fuentes distintas. El corpus continúa incompleto.

La propuesta de alternativas está en [propuestas/fuentes_reutilizables.md](propuestas/fuentes_reutilizables.md). El usuario aprobó y se incorporó el primer bloque: encías, empastes y procedencia editorial de 2020. Las opciones pediátricas, lesiones persistentes y las nuevas fuentes de 2023/2026 siguen pendientes; no se activaron y no se declaran resueltos los 22 pendientes.

La comprobación de citas verifica presencia literal, no que cada afirmación se deduzca de la cita. El modelo puede equivocarse al declarar suficiencia. Estas limitaciones siguen requiriendo evaluación con preguntas reales, especialmente al aumentar el corpus. Las métricas anteriores de caries no deben presentarse como métricas de esta colección ampliada.

Cada turno es independiente; no se guarda historial de conversaciones en el servidor.
La interfaz web se conecta mediante `POST /chat/` del backend: después del análisis,
«Entender el resultado» envía la categoría y la pregunta a este mismo RAG. El
historial visible se reinicia al cambiar o volver a analizar la imagen. Ver
`Backend/README.md` para preparar dependencias y Ollama. La foto no se envía al LLM.

**Comprobaciones**

```powershell
python -m unittest discover -s final_docker/ChatbotRAG -p "test_*.py"
```

Los resultados de pruebas previas se conservan en `resultados/`. Los resultados del corpus con síntesis son históricos y no describen el corpus original corregido. `revisar_depuracion.py` ejecuta siete preguntas fijas, con la misma configuración de E5 y Qwen antes y después del filtro; `resultados/depuracion_indice_antes.json` y `resultados/depuracion_indice_despues.json` conservan fragmentos, respuestas, comprobación de citas, tiempos y hashes de los documentos originales. La ejecución posterior exige que esos hashes coincidan. Esta prueba funcional no constituye una evaluación representativa de recuperación ni mide la corrección clínica; pasar la validación de formato y citas tampoco demuestra respaldo de todas las afirmaciones.

En esta prueba, las preguntas con descargas en sus tres primeros resultados pasaron de 3/7 a 0/7. Las salidas que superaron la comprobación mecánica de formato/citas pasaron de 6/7 a 7/7; **esto no es una tasa de respuestas correctas**. La revisión del respaldo detectó pendientes en caries sin dolor (no recupera el apartado de síntomas), agenesia (generaliza un promedio de un subtipo) y manchas (no recupera causas suficientes). `resultados/comparacion_depuracion.json` resume los resultados. No se cambiaron las instrucciones de Qwen ni el algoritmo de búsqueda durante esta comparación.

Estos resultados describen la depuración inicial. Los cambios posteriores de recuperación e instrucciones se guardan por separado en `depuracion_indice_ajuste_recuperacion.json`; la revisión adicional, en `depuracion_indice_revision_respaldo.json`. `evaluar_chat_actual.py` prueba las diez preguntas humanas ya recopiladas con búsqueda automática, sin enviar a Qwen la suficiencia esperada ni los IDs fijados en los ejercicios antiguos. Los informes incluyen versiones de instrucciones/revisor y el hash del corpus. Las preguntas ya se habían usado: no son un conjunto de prueba independiente.

La búsqueda versión 6 reconocía también expresiones de etapa temprana y preguntas como «cuenta como» o «quiere decir», además de revertir, detener o frenar el deterioro. No afirma que un caso sea reversible. Los informes del caso `publicada_05` con versiones 2, 3 y 4 se conservan como experimentos: el complemento léxico probado en 3/4 no resolvió el fallo e introdujo resultados irrelevantes, por lo que se retiró. `evaluar_chat_actual.py --ids publicada_05 --salida resultados/nueva_revision_reversibilidad.json` permite repetir ese caso sin sobrescribir informes. El nombre por defecto incluye las versiones de instrucciones, revisor y búsqueda. Las pruebas sobre casos ya conocidos no son una estimación de calidad global.

La ejecución completa de la versión 5 se guarda en `resultados/validacion_chat_v10_revisado_v2_busqueda_v5.json`: en las diez preguntas previamente usadas coincidió la decisión de suficiencia con la esperada (dos respuestas educativas y ocho abstenciones). Esto no demuestra que todas las afirmaciones sean correctas ni mide generalización. El caso de reversibilidad recuperó texto sobre la etapa temprana, a diferencia de los intentos anteriores. El corpus siguió siendo el de siete fuentes originales y 278 fragmentos. En aquella comprobación pasaron 34 pruebas del RAG, cinco pruebas HTTP del backend con un clasificador simulado, y la compilación y ESLint del frontend. Posteriormente se recuperó el checkpoint de imágenes desde `Modelo/`; ver `Backend/README.md`. El clasificador y el chat ya están integrados en la aplicación web; ver `Backend/README.md`.

El bloque NIDCR/editorial se evaluó con `evaluar_bloque_fuentes.py`. La primera ejecución y el ajuste posterior se conservan en `resultados/bloque_nidcr_editorial_2020.json` y `resultados/bloque_nidcr_editorial_2020_v2.json`; el resumen está en `resultados/resumen_bloque_fuentes.json`. En la última prueba de nueve preguntas, el acierto entre tres resultados sobre las cuatro preguntas educativas anotadas pasó de 2/4 con el corpus anterior a 3/4 con el actual, usando en ambos la búsqueda versión 6. La evaluación profesional de encías mejoró; caries temprana sigue sin recuperar el pasaje pertinente. Hubo dos respuestas educativas mostradas, cinco abstenciones necesarias y dos abstenciones innecesarias según la rúbrica (caries temprana y extracción/agenesia). En esta última, se recuperó la definición, pero el revisor fue demasiado conservador. Esto no es una estimación representativa de calidad clínica ni prueba de fidelidad de todas las afirmaciones.

Ese resultado del bloque documental es histórico. La corrección posterior se
prueba con `evaluar_abstenciones.py`, manteniendo el corpus de nueve fuentes y
287 fragmentos. `resultados/abstenciones_antes_v7.json` conserva el punto de partida;
`resultados/abstenciones_final_v19.json` y `resultados/resumen_abstenciones_v19.json`
registran la búsqueda 9, instrucciones 19 y revisor 4. Se conservan los intentos
intermedios para no ocultar las regresiones observadas durante el ajuste.

En las nueve preguntas originales, el acierto de recuperación anotado pasó de
3/4 a 4/4 y las decisiones de suficiencia coincidentes de 6/9 a 9/9. Ahora se
muestran las cuatro explicaciones educativas y se mantienen las cinco
abstenciones necesarias. Con las ocho variantes adicionales, se obtuvieron
nueve respuestas educativas y ocho abstenciones: 17/17 decisiones coincidentes,
sin bloqueos técnicos. Se incluyeron la pregunta genérica de gingivitis,
diagnóstico por foto, precios, dosis y una decisión personal sobre un empaste.

La inspección del asistente detectó una cita adicional sobre un promedio de
dientes ausentes que no aporta al contraste extracción/agenesia, aunque otra
cita sí respalda la definición. El revisor no la rechazó. Algunas paráfrasis
todavía recuperan un tercer pasaje ajeno al tema. Esto queda registrado como
límite; una decisión de suficiencia acertada no garantiza que todas las citas
sean pertinentes ni demuestra corrección clínica. Sigue pendiente una revisión
humana y una evaluación independiente con preguntas nuevas.

Para repetir la prueba sin sobrescribir los informes:

```powershell
Backend/.venv/Scripts/python.exe final_docker/ChatbotRAG/evaluar_abstenciones.py --salida nueva_revision_abstenciones.json --variantes
```

No se encontraron fragmentos exactamente duplicados ni pares con Jaccard de cinco palabras >= 0.8 en los resultados de estas preguntas. La inspección del asistente sí detectó repetición conceptual entre las explicaciones de placa/sarro, por lo que no se declara resuelta la redundancia semántica. Los dos textos mostrados respaldan el punto principal, pero añaden información relacionada no necesaria; la revisión humana continúa pendiente. Se registró la discrepancia de la referencia de Zhang (2025 en la ficha editorial frente a 2015 en PubMed, PMID 25815384), sin corregir silenciosamente el original ni indexar esa bibliografía. Pasan 40 pruebas de integridad y flujo; no son 40 validaciones clínicas.
