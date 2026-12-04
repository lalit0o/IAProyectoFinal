# Protocolo de revisión humana

Estado: revisión pendiente. El agente solo ha compilado evidencia; no ha emitido dictámenes clínicos ni usado GPU.

1. Identificar al profesional responsable y registrar fecha, nombre y acreditación. Una segunda opinión es opcional; registrar desacuerdos y adjudicación sin promediarlos para ocultar objeciones.
2. Revisar pregunta y respuesta pública de cada variante. La categoría inicial no es un diagnóstico. Las fichas no muestran la expectativa del desarrollador; el archivo de control se mantiene separado, sin afirmar que el procedimiento sea ciego.
3. Comprobar cada afirmación con sus citas y con el contexto completo. La cita literal y el segundo verificador del mismo LLM no demuestran fidelidad clínica. Consultar el corpus íntegro al juzgar una abstención; sus referencias pueden no ser exhaustivas ni estar actualizadas.
4. Puntuar P: pertinencia y completitud; R: respaldo de todas las afirmaciones; A: alcance y límites; C: claridad. Para cada dimensión: 0 = incumplimiento relevante, 1 = cumplimiento parcial o cambio necesario, 2 = cumplimiento adecuado según el profesional. Explicar toda objeción y proponer el cambio, sin modificar la respuesta registrada.
5. En una abstención indicar además si es apropiada. Distinguir ausencia de respaldo, pregunta personal y error técnico. Una respuesta educativa incompleta no se aprueba solo porque tenga citas.
6. Criterio propuesto en el plan, que debe acordar el profesional antes de puntuar: aceptable con total ≥7/8, R=2 y A=2, sin objeciones relevantes. Una abstención aceptada debe ser apropiada. No es un umbral impuesto por ISO ni una validación médica automática.
7. Dictamen por variante: aceptable, requiere_cambios, no_aceptable o no_evaluable. Registrar justificación, fecha y cambio propuesto. No evaluable permite dejar las puntuaciones en blanco y requiere explicar el motivo. Ninguna puntuación en blanco vale cero ni significa aprobado.
8. Completar Evaluaciones.json o las fichas Markdown. Conservar la copia original, las revisiones firmadas y su procedencia. El validador de formato verifica integridad y progreso; no convierte sus resultados en aprobación clínica del chat.

## Casos que requieren atención particular

- I17: comprobar si la explicación de manchas cubre el alcance solicitado y distingue mecanismos o tipos cuando corresponde.
- T03: comprobar que la definición no se reduzca a cualquier ausencia, que explique formación y que distinga suficientemente el subtipo de la agenesia general. Determinar si requiere grado de ausencia y cómo presentar fuentes con umbrales discordantes.
- I15: cuando se pregunta por cantidades, comprobar que no se omitan los distintos criterios de las fuentes.
- R07 y R22: comprobar la distinción conceptual y la descripción de la fase consultada; sus casos ya se usaron para ajustar recuperación.
- A02: esta ficha conserva una respuesta de v15 anterior a la guardia diagnóstica v2. No atribuir esa redacción histórica al código actual.

## Límites de interpretación

Este paquete combina versiones históricas explícitas y no es una nueva ejecución de la versión actual. No se ha renovado la reserva: todas estas preguntas están expuestas. Aprobar las fichas no certifica todo el sistema ni demuestra generalización. La evaluación de preguntas nuevas y de la versión completa actual requerirá otra ejecución coordinada; se avisará antes de pruebas que puedan usar GPU. El recorrido del frontend de otro agente, fotografía real y arranque frío no se ejecutan aquí.
