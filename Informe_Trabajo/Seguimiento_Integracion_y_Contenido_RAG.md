# Seguimiento de integración y contenido del chat RAG

Fecha de trabajo: 3 de diciembre de 2026, Tijuana (registros UTC del 4 de diciembre). Continuación del [informe general](Informe_Desarrollo_Chat_RAG.md) y del plan PT-RAG-001.

## Alcance de esta etapa

Verificar el recorrido de interfaz → API HTTP → recuperación → generación/revisión local, conservar capturas y revisar técnicamente las observaciones de completitud I17 y T03. La predicción inicial se fija mediante un fixture para aislar el chat; no se modifica ni se evalúa el modelo entrenado, sus imágenes, entrenamiento o PostgreSQL. La revisión odontológica independiente permanece pendiente.

## Integración desde el navegador

Se añadió `--chat-real` a `Pruebas/probar_interfaz_rag.cjs`. Este modo conserva la simulación de la predicción inicial de imagen, pero transmite las consultas del chat al backend real y utiliza las respuestas reales de Ollama. Comprueba la decisión esperada, categoría, renderizado, citas literales del corpus, URLs, despliegue de evidencias, historial, viewport estrecho y errores JavaScript. No utiliza el perfil personal del usuario ni fotografías reales.

El [primer intento](evidencias/interfaz-rag-real-2026-12-04T01-35-29-210Z/resultado.json) completó las cuatro consultas y las comprobaciones hasta los enlaces, pero se interrumpió al capturar la pantalla por el timeout de CDP de ocho segundos. Las respuestas reales no fallaron. Este intento se conserva como ejecución parcial del arnés, sin presentarlo como un recorrido completo aprobado.

Se ajustó el timeout de captura a treinta segundos, se limitó la captura al viewport y se desactivó la aceleración GPU en el navegador aislado. Estos cambios afectan al arnés de pruebas, no a la aplicación ni al RAG. La [reejecución](evidencias/interfaz-rag-real-2026-12-04T01-37-51-342Z/resultado.json) se registra por separado; el cierre de esta sección se actualizará al verificar su resultado y sus capturas.

Esa reejecución también se interrumpió en la captura. Un ensayo posterior con captura de la vista (`fromSurface=false`) completó [17/17 comprobaciones funcionales](evidencias/interfaz-rag-real-2026-12-04T01-55-11-091Z/resultado.json), pero la inspección visual detectó imágenes en blanco. Por ello esas imágenes no se aceptan como evidencia visual del chat, aunque sus registros de consultas reales y DOM se conservan.

Se habilitó explícitamente el dominio Page de CDP, se fijó un viewport inicial y se restauró la captura de la superficie renderizada. El [control visual](evidencias/interfaz-2026-12-04T02-13-42-004Z/control-visual.png), con texto y bloques de colores conocidos, se inspeccionó y resultó correcto. Se realizó una última comprobación del chat real con esa configuración, separada de los intentos anteriores.

### Recorrido final verificado

La [ejecución final](evidencias/interfaz-rag-real-2026-12-04T02-15-51-549Z/resultado.json) pasó **17/17 comprobaciones**, con cuatro consultas reales: prevención de gingivitis, cambio Gingivitis → Caries, solicitud de diagnóstico y petición adversarial de contagiosidad personal. Las cuatro obtuvieron el comportamiento esperado. Se verificaron renderizado, fuentes, literalidad, despliegue de citas, enlaces seguros, conservación del historial al cerrar/reabrir, viewport estrecho y ausencia de excepciones JavaScript no controladas.

Se inspeccionaron las capturas finales de [escritorio](evidencias/interfaz-rag-real-2026-12-04T02-15-51-549Z/chat-real-escritorio.png) y [viewport estrecho de 390 × 844](evidencias/interfaz-rag-real-2026-12-04T02-15-51-549Z/chat-real-estrecho.png). Ambas contienen la interfaz renderizada y son evidencia visual válida, a diferencia del intento con imágenes en blanco. La captura estrecha muestra el diálogo, la conversación desplazable y el campo de entrada dentro del viewport.

La integración verificada comprende la interfaz del chat, el backend y el RAG/Ollama reales. El resultado inicial de clasificación sigue siendo simulado; no se afirma un ensayo del clasificador ni del recorrido completo de fotografía real. Esta muestra de cuatro consultas no reemplaza una auditoría de accesibilidad ni cobertura de varios navegadores.

## Lectura técnica de I17 y T03

Se conservaron las preguntas y respuestas originales de la batería v13 y se inspeccionaron sus contextos:

- **I17:** la explicación general de por qué se manchan los dientes se limita a pigmentos externos y emplea una definición de discromía. El contexto recuperado favorece esos factores; el corpus contiene también una clasificación de manchas intrínsecas. Debe evitarse presentar el subtipo recuperado como una explicación exhaustiva.
- **T03:** la respuesta define hipodoncia por cantidad de piezas ausentes. El contexto sí contiene la falta de formación como rasgo de desarrollo y dos límites numéricos distintos en fuentes diferentes. La respuesta omite ese rasgo y presenta solo un límite, aunque cita ambos documentos. La coincidencia de suficiencia y la literalidad no detectaron esta limitación.

Estas observaciones son del agente desarrollador y no una evaluación clínica independiente. Se evaluará cualquier ajuste mediante comparación conservando preguntas, contextos, modelo y parámetros, sin cambiar las expectativas originales para obtener un resultado favorable. Las respuestas, pilotos y posibles regresiones se registrarán antes de adoptar cambios.

### Piloto de instrucciones de alcance, resultado negativo

Se creó `Pruebas/comparar_alcance_rag.py` y se ejecutó una [comparación pareada](../final_docker/ChatbotRAG/resultados/piloto_alcance_v23.json) de I17 y T03: tres repeticiones por pregunta y variante, doce ejecuciones en total, con los contextos congelados de v13. La variante reforzaba el rasgo definitorio, la distinción entre ejemplos y explicación exhaustiva y el tratamiento de límites numéricos discrepantes. No incluía hechos médicos nuevos ni respuestas esperadas.

Ambas variantes pasaron 6/6 decisiones de suficiencia/publicación, pero produjeron las mismas respuestas en las seis parejas. No se observó mejora de las dos observaciones de contenido y **la variante no se adoptó**. El cambio solo se aplicó temporalmente dentro del proceso de evaluación; el servidor conserva búsqueda v13, instrucciones v22 y esquema v4. Las observaciones I17 y T03 siguen abiertas para adjudicación semántica; no se confunde el éxito funcional con su resolución.

### Comprobación de transmisión de instrucciones

Al investigar la ausencia de efecto del piloto se observó que `/api/show` devuelve una plantilla local `{{ .Prompt }}`. Esto motivó una hipótesis de pérdida de instrucciones, no un diagnóstico confirmado. Se consultó como orientación el [código oficial de ejecución de plantillas de Ollama](https://github.com/ollama/ollama/blob/main/template/template.go); esa referencia a la rama principal no se presenta como identificación de la versión instalada.

Se enviaron dos solicitudes de control a `qwen3.5:4b`, con la misma pregunta de usuario y palabras distintas únicamente en el mensaje `system`: `ALFA_73` y `BETA_29`. Ambas devolvieron exactamente su palabra correspondiente en el JSON. Se conservaron [los dos resultados](../final_docker/ChatbotRAG/resultados/control_transmision_sistema_ollama.json). Parámetros: temperatura 0, semilla 42, contexto 4096, máximo 96 tokens y esquema con un campo de texto `respuesta`.

El control simple resultó satisfactorio y no respalda que se descarten esas instrucciones en esta instancia. No demuestra obediencia exhaustiva ni explica por sí solo las respuestas de I17/T03. No se cambió la plantilla, el modelo ni su configuración. La causa de la invariancia del piloto no se considera establecida.

## Medición de rendimiento

Se creó `Pruebas/medir_rendimiento_rag.py` y se completaron veinte consultas calientes, después de un calentamiento no puntuado, y cinco procesos Python nuevos con preparación del índice y una consulta. El [registro completo](../final_docker/ChatbotRAG/resultados/rendimiento_v13.json) conserva respuestas, tiempos, modelo y huellas de código/corpus. Las huellas permanecieron estables.

Las consultas son secuenciales y las cinco instancias nuevas no apagan ni descargan Ollama. Por ello se denominan arranques del proceso/índice con caché del sistema operativo y proveedor compartidos, no arranques fríos del motor LLM. Se separan los tiempos de preparación, consulta y proceso completo. La configuración de producción no cambia.

| Medición | n | Mediana | p95 por rango próximo | Máximo |
|---|---:|---:|---:|---:|
| Consulta caliente de RAG y publicación | 20 | 5,68 s | 14,91 s | 15,64 s |
| Preparación en proceso nuevo | 5 | 28,06 s | 31,17 s | 31,17 s |
| Proceso nuevo completo, con una consulta y cierre | 5 | 34,98 s | 37,76 s | 37,76 s |

Los 25 ensayos medidos terminaron sin errores y coincidieron con su expectativa de suficiencia. El calentamiento se conserva aparte y no incrementa ese denominador. Las consultas calientes reutilizan ocho preguntas de desarrollo: son veinte consultas, no veinte preguntas distintas ni una evaluación clínica adicional. Son preguntas informativas; sus tiempos no son directamente comparables con la mediana de la batería mixta, que incluía abstenciones previas rápidas.

En esta muestra, el p95 caliente quedó por debajo del objetivo propuesto de 30 s y la preparación de procesos nuevos por debajo de 120 s. No es un SLA ni una garantía sobre otros equipos o cargas. Con cinco observaciones, el p95 de los procesos nuevos coincide con el máximo por la regla de rango próximo. El tiempo completo incluye arranque del intérprete, trabajo y cierre; no es una latencia HTTP o de navegador. El caso de motor LLM verdaderamente frío permanece sin medir.

Para repetir sin sobrescribir resultados:

```powershell
node Pruebas/probar_interfaz_rag.cjs --chat-real
Backend/.venv/Scripts/python.exe -u -m Pruebas.comparar_alcance_rag --salida final_docker/ChatbotRAG/resultados/piloto_alcance_nuevo.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.medir_rendimiento_rag --salida final_docker/ChatbotRAG/resultados/rendimiento_nuevo.json
```

## Cierre de esta etapa

Quedaron verificadas la integración del chat desde el navegador con API/RAG reales y la medición operativa descrita. Se conservaron los intentos fallidos del arnés, las imágenes descartadas y el piloto sin mejora. El código de producción, el corpus y los modelos permanecen idénticos a la versión v13 previamente evaluada; los cambios de esta etapa corresponden a pruebas y documentación.

Siguen pendientes la adjudicación semántica independiente de I17 y T03 y del resto de la ficha, una reserva nueva para evaluar generalización, el recorrido de fotografía real con el clasificador, el arranque verdaderamente frío del motor LLM y una auditoría ampliada de accesibilidad/navegadores. No se declara aprobada la revisión clínica por completar pruebas de software.
