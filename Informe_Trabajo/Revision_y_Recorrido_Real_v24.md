# Revisión documental y recorrido real del chat — instrucciones v24

Plan PT-RAG-001. Continuación del 3 de diciembre de 2026 en Tijuana; registros en UTC del 4 de diciembre. El usuario autorizó usar GPU y pidió revisión odontológica, recorrido real y commit/push de todo lo actualizado a su rama `Gael`.

## Revisión de contenido realizada

Se preparó un paquete local de 90 preguntas (`Paquete_Revision_Odontologica_v1/Indice.md`), con respuestas públicas, fuentes, citas y contexto completo. Contiene 270 registros históricos de repetición agrupados en 90 variantes públicas. Se preservan las versiones observadas: 57 casos de búsqueda v15/instrucciones v22, 30 de búsqueda v16/instrucciones v22 y tres de búsqueda v16/instrucciones v23. No es una ejecución nueva de una sola versión actual. Las fichas profesionales quedan sin puntuar; sus campos nulos no equivalen a cero ni a aprobación. El paquete y su copia ZIP se conservan como material local y no se incluyen en la entrega del repositorio.

La [revisión documental asistida por IA](Revision_Documental_Odontologica_IA_v1/Informe.md) examinó las 90 preguntas y respuestas, los pasajes citados y sus límites. Se contrastaron seis fuentes oficiales: NIDCR, MedlinePlus y NHS, cuyos enlaces se conservan en el informe. Resultado de esta lectura: 49 variantes sin discrepancia documental identificada, 33 abstenciones conservadoras, siete observaciones de alcance o claridad y una corrección recomendada en T09.

Esta revisión la realiza el asistente que desarrolla el sistema, sin acreditación odontológica atribuida ni independencia clínica. No se presenta como examen de pacientes, aceptación médica, revisión ciega o evidencia de generalización. Las observaciones de C02, I04, I07, I15, R21, R22 y T03 quedan disponibles para adjudicación profesional. No se cambian sus respuestas históricas ni se aprueban por el solo hecho de tener citas.

## Fotografía y recorrido completamente real

Se utilizó la fotografía pública [Gingivitis-before.JPG](https://commons.wikimedia.org/wiki/File:Gingivitis-before.JPG), autor Onetimeuseaccount, licencia CC0 1.0. La miniatura publicada de 960 píxeles está en `Pruebas/fixtures`, con [procedencia y licencia](../Pruebas/fixtures/foto_gingivitis_cc0.json). No es una imagen del usuario ni se añade al dataset de entrenamiento. La descarga del original respondió 429; se descargó la miniatura ofrecida por la misma página, sin modificarla.

El [arnés](../Pruebas/probar_recorrido_foto_real.cjs) usa Edge headless aislado con perfil temporal, sin interceptar ni reemplazar `fetch`. Sube la foto mediante el control de archivos, llama a la API real de clasificación y usa el resultado real para abrir el chat. Las seis consultas atraviesan frontend, API, recuperación y Ollama reales. El navegador tiene desactivada su aceleración GPU; durante la inferencia se observó `qwen3.5:4b` cargado en Ollama con 3.140.495.604 bytes de VRAM. No se entrenó ni modificó ningún modelo.

La categoría obtenida fue Gingivitis, puntuación 81,34 %. Es una salida de un solo caso de integración; no es exactitud del clasificador ni una probabilidad clínica validada. Se comprobó la presencia de las seis puntuaciones, los avisos sobre predicción frente a diagnóstico, las respuestas, citas literales, enlaces seguros, renderizado, historial al cerrar/reabrir y ausencia de excepciones JavaScript.

## Hallazgo T09 y corrección del alcance

El [primer recorrido](evidencias/recorrido-foto-real-2026-12-04T07-16-42-666Z/resultado.json) pasó **25/26** controles. La integración técnica funcionó, pero la frase sobre flúor decía que podía revertir las caries sin conservar la etapa de la cita. La fuente distingue daño temprano de cavidad formada. [NIDCR, Tooth Decay](https://www.nidcr.nih.gov/health-info/tooth-decay).

Se ensayó un criterio genérico de alcance antes del contexto, sin insertar una respuesta clínica fija: conservar etapas y condiciones de la fuente y no presentar una posibilidad de daño inicial como válida para cualquier etapa. El [piloto pareado](../final_docker/ChatbotRAG/resultados/piloto_alcance_fluor.json) comprendió tres repeticiones por variante. La respuesta anterior omitió la etapa 3/3; la candidata conservó «caries dental temprana» 3/3. Ambas ya respondían con suficiencia verdadera: la mejora es del alcance, no de la tasa de respuestas.

La activación se limita a consultas que mencionan la palabra flúor y tratan sobre caries según el vocabulario de recuperación. Se conserva la pregunta entera, incluidas dosis, costos o subpreguntas; las guardias personales siguen funcionando antes de generar. No se activa por la palabra fluorosis. La [comparación de mensajes en 90 casos](../final_docker/ChatbotRAG/resultados/regresion_alcance_fluor_v24.json) solo detecta cambios en T09 y R25 frente a v23.

La regresión real posterior pasó **15/15 ensayos**: T09, R25 y tres variantes/controles, tres repeticiones por pregunta. Comprueba etapa cuando se afirma reversión, contrato, citas y abstención ante dosis personal. Las huellas se mantuvieron estables. Las [pruebas de componentes](../final_docker/ChatbotRAG/resultados/componentes_instrucciones_v24.json) pasaron **146/146**. Se conserva un [archivo del código registrado](evidencias/linea_base_alcance_fluor_v24/manifest.json).

## Recorrido final y disposición

Después de cargar instrucciones v24 reiniciando únicamente la API, el [segundo recorrido completo](evidencias/recorrido-foto-real-2026-12-04T07-23-56-583Z/resultado.json) pasó **26/26** controles. Se repitió la subida y clasificación real, no solo la última pregunta. Se conservaron búsqueda v16, guardia v2, esquema v4, validación literal v2 y revisor v5. Las huellas de código y foto permanecieron estables durante cada recorrido.

Se inspeccionaron visualmente las capturas de [predicción real](evidencias/recorrido-foto-real-2026-12-04T07-23-56-583Z/01-prediccion-real.png) y [chat y citas reales](evidencias/recorrido-foto-real-2026-12-04T07-23-56-583Z/02-chat-real.png): ambas contienen la interfaz renderizada, la foto y el contenido esperado. El resultado no se basa en capturas en blanco. La respuesta final a la pregunta de flúor conserva «caries dental temprana» y su cita literal; T03 conserva formación, y la pregunta personal conserva su abstención.

Se atiende T09 en los casos observados y se mantiene el primer fallo para comparación. No se presenta la revisión histórica de 90 preguntas como reevaluación completa de v24; solo dos mensajes conocidos cambian, y se ejecutan las regresiones focalizadas y el recorrido indicados. No se suman componentes, comparaciones y consultas como si fueran pacientes o preguntas independientes.

## Verificación de entrega y pendientes

- `npm run build` en `Front`: satisfactorio.
- `npm run lint` en `Front`: un error `preserve-caught-error` en `src/services/api.ts:11` por falta de `cause` al relanzar un error. Se conserva y comunica; no se edita ese código del otro agente.
- Paquete de revisión: hashes de todos los archivos, integridad ZIP y 90 fichas profesionales pendientes verificados; revisión IA separada de la profesional.
- Revisión de archivos a entregar: sin tokens ni claves privadas en los patrones examinados. No se versionan pesos, entornos virtuales, secretos ni perfiles del navegador.
- Destino de entrega: rama local y remota existentes `Gael`, repositorio `origin`. El commit incluirá código, pruebas, documentos y evidencia acumulados, además del trabajo actual del frontend por solicitud del usuario. El resultado del push se comunica en el cierre de la sesión.

Permanecen pendientes el dictamen odontológico profesional independiente, la adjudicación de las siete observaciones, el error de lint del frontend y el arranque verdaderamente frío del motor LLM. Esta ejecución no descarga Ollama ni mide un arranque frío, y no retoma la accesibilidad aplazada. El clasificador entrenado, entrenamiento, pesos y PostgreSQL no se modifican.
