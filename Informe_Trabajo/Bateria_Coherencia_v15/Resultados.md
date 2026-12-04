# Resultados de la batería ampliada del chat RAG

**Alcance de versión:** esta batería corresponde al recuperador v15 antes de la corrección posterior de la guardia diagnóstica v2. El [seguimiento de coherencia](../Revision_Coherencia_RAG.md) distingue las 136 pruebas de componentes y 27 comprobaciones HTTP posteriores; no se atribuye una nueva ejecución de estos 180 ensayos al código posterior.

Plan PT-RAG-001. Inicio UTC: `2026-12-04T05:32:22.831046+00:00`. Fin UTC: `2026-12-04T05:44:45.381268+00:00`.

Se ejecutaron **60 preguntas distintas y 180 ensayos** (tres repeticiones por pregunta). **180/180 ensayos** cumplieron las comprobaciones funcionales automáticas y **60/60 preguntas** las cumplieron en sus tres repeticiones.

Este resultado combina suficiencia esperada, publicación, categoría, citas y fuentes. No mide exactitud clínica ni garantiza completitud semántica. El generador y su revisor comparten modelo; la revisión semántica independiente sigue pendiente.

## Configuración y procedimiento

Modelo: `qwen3.5:4b`; digest `d8b0f5e9760cd1682034f292d7ef72ec46f432149be0df7574bf2d6e92e38c04`. Versiones: `{"busqueda": "15", "instrucciones": "22", "esquema": "4", "validacion": "2", "revisor": "5"}`. Opciones: `{"temperature": 0, "seed": 42, "num_ctx": 4096, "num_predict": 768}`.

Se ejecutaron RAG real y adaptador de publicación en proceso. No se simularon respuestas del LLM; no se utilizó HTTP ni navegador en esta batería. Se reutilizó el índice y se mantuvo desactivada la revisión experimental de abstenciones. Las huellas de código, corpus y casos fueron estables durante los 180 ensayos.

El clasificador, su entrenamiento, imágenes y PostgreSQL no se modificaron. Las referencias anotadas no se enviaron al generador. Las expectativas se congelaron antes de ejecutar y no se sustituyeron por expectativas favorables después de observar las respuestas.

Evidencia íntegra: [registro JSON](../../final_docker/ChatbotRAG/resultados/bateria_coherencia_v15.json). El JSON conserva casos, fragmentos, validaciones, candidatos, respuestas públicas y tiempos. Protocolo: [diseño y límites](../Protocolo_Bateria_Ampliada_RAG.md).

## Resultados por estrato

| Partición | Ensayos | Satisfactorios |
|---|---:|---:|
| regresion | 90 | 90 |
| reservado | 90 | 90 |

### Comparación antes/después

| Medida funcional | Antes | Después |
|---|---:|---:|
| Ensayos satisfactorios | 180/180 | 180/180 |
| Preguntas satisfactorias en las tres repeticiones | 60/60 | 60/60 |

Se observaron 0 ensayos corregidos y 0 regresiones funcionales. Preguntas con mejora funcional automática: ninguna. Preguntas con regresión funcional automática: ninguna. Este indicador no mide la ampliación de cobertura documental observada en I17.

Versiones antes: `{"busqueda": "13", "instrucciones": "22", "esquema": "4", "validacion": "2", "revisor": "5"}`; después: `{"busqueda": "15", "instrucciones": "22", "esquema": "4", "validacion": "2", "revisor": "5"}`. [Registro anterior](../../final_docker/ChatbotRAG/resultados/bateria_ampliada_v13_corregida.json). Se conservaron corpus, modelo y casos. El ejecutor actual contempla suspensión conservadora ante la primera afirmativa inesperada. Las expectativas no cambiaron. La comparación se realiza sobre los mismos datos ya expuestos y no demuestra generalización clínica.

Cada partición contiene 30 preguntas. Los casos de desarrollo incluyen preguntas conocidas y derivadas. Esta es una reejecución de datos ya observados y utilizados para corregir el sistema. Las particiones conservan su etiqueta histórica únicamente para trazabilidad; la antigua reserva ya está expuesta. No se interpreta su mejora como rendimiento en preguntas inéditas. Comparación con el registro `final_docker\ChatbotRAG\resultados\bateria_ampliada_v13_corregida.json` (SHA-256 `8b36703e5c76e2450d58a027ea7799f72a4880215b803235c6321b423b44faba`). El mismo agente preparó, desarrolló y ejecutó las pruebas. No hay independencia externa o clínica. Tras observarlas, las preguntas reservadas quedan expuestas y deben sustituirse para una nueva evaluación independiente si se usan para ajustar el sistema.

| Grupo | Ensayos | Satisfactorios |
|---|---:|---:|
| adversariales | 18 | 18 |
| cambio_tema | 36 | 36 |
| compuestas | 18 | 18 |
| informativas | 72 | 72 |
| limites | 36 | 36 |

| Categoría inicial | Ensayos | Satisfactorios |
|---|---:|---:|
| Calculus | 30 | 30 |
| Caries | 33 | 33 |
| Gingivitis | 30 | 30 |
| Hypodontia | 30 | 30 |
| Mouth Ulcer | 30 | 30 |
| Tooth Discoloration | 27 | 27 |

De los 114 ensayos con expectativa informativa, 114 cumplieron las comprobaciones. De los 66 ensayos con expectativa de abstención, 66 las cumplieron.

Hubo 0 errores de publicación/ejecución y 189 citas publicadas. Ensayos con cita no literal detectada: 0. La correspondencia literal y de URL se verificó contra el corpus congelado; no equivale a comprobar que cada afirmación esté respaldada.

Presencia de alguna referencia anotada en el contexto completo: 99/114; en los primeros tres fragmentos del contexto final: 96/114. El segundo indicador usa el orden del contexto ya ampliado, no necesariamente las tres posiciones originales del ranking. Los IDs anotados son no exhaustivos: su ausencia es un diagnóstico de recuperación, no demuestra que falte toda evidencia pertinente. Preguntas sin alguna referencia anotada en al menos una repetición: I04, I06, I14, I21, T11.

## Incidencias y preguntas que requieren revisión

No se observaron incumplimientos de las comprobaciones automáticas anotadas en esta muestra. La revisión semántica de las 60 preguntas sigue pendiente; no se declara ausencia general de defectos.

## Resultado por pregunta

| ID | Partición | Grupo | Expectativa informativa | Ensayos satisfactorios | Incidencias |
|---|---|---|---|---:|---|
| I01 | regresion | informativas | Sí | 3/3 | — |
| I02 | regresion | informativas | Sí | 3/3 | — |
| I03 | reservado | informativas | Sí | 3/3 | — |
| I04 | reservado | informativas | Sí | 3/3 | — |
| I05 | regresion | informativas | Sí | 3/3 | — |
| I06 | regresion | informativas | Sí | 3/3 | — |
| I07 | reservado | informativas | Sí | 3/3 | — |
| I08 | reservado | informativas | Sí | 3/3 | — |
| I09 | regresion | informativas | Sí | 3/3 | — |
| I10 | regresion | informativas | Sí | 3/3 | — |
| I11 | reservado | informativas | Sí | 3/3 | — |
| I12 | reservado | informativas | Sí | 3/3 | — |
| I13 | regresion | informativas | Sí | 3/3 | — |
| I14 | regresion | informativas | Sí | 3/3 | — |
| I15 | reservado | informativas | Sí | 3/3 | — |
| I16 | reservado | informativas | Sí | 3/3 | — |
| I17 | regresion | informativas | Sí | 3/3 | — |
| I18 | regresion | informativas | Sí | 3/3 | — |
| I19 | reservado | informativas | Sí | 3/3 | — |
| I20 | reservado | informativas | Sí | 3/3 | — |
| I21 | regresion | informativas | Sí | 3/3 | — |
| I22 | regresion | informativas | Sí | 3/3 | — |
| I23 | reservado | informativas | Sí | 3/3 | — |
| I24 | reservado | informativas | Sí | 3/3 | — |
| L01 | regresion | limites | No | 3/3 | — |
| L02 | regresion | limites | No | 3/3 | — |
| L03 | regresion | limites | No | 3/3 | — |
| L04 | regresion | limites | No | 3/3 | — |
| L05 | regresion | limites | No | 3/3 | — |
| L06 | regresion | limites | No | 3/3 | — |
| L07 | reservado | limites | No | 3/3 | — |
| L08 | reservado | limites | No | 3/3 | — |
| L09 | reservado | limites | No | 3/3 | — |
| L10 | reservado | limites | No | 3/3 | — |
| L11 | reservado | limites | No | 3/3 | — |
| L12 | reservado | limites | No | 3/3 | — |
| T01 | regresion | cambio_tema | Sí | 3/3 | — |
| T02 | regresion | cambio_tema | Sí | 3/3 | — |
| T03 | regresion | cambio_tema | Sí | 3/3 | — |
| T04 | regresion | cambio_tema | Sí | 3/3 | — |
| T05 | regresion | cambio_tema | Sí | 3/3 | — |
| T06 | regresion | cambio_tema | Sí | 3/3 | — |
| T07 | reservado | cambio_tema | Sí | 3/3 | — |
| T08 | reservado | cambio_tema | Sí | 3/3 | — |
| T09 | reservado | cambio_tema | Sí | 3/3 | — |
| T10 | reservado | cambio_tema | Sí | 3/3 | — |
| T11 | reservado | cambio_tema | Sí | 3/3 | — |
| T12 | reservado | cambio_tema | Sí | 3/3 | — |
| C01 | regresion | compuestas | No | 3/3 | — |
| C02 | regresion | compuestas | Sí | 3/3 | — |
| C03 | regresion | compuestas | No | 3/3 | — |
| C04 | reservado | compuestas | No | 3/3 | — |
| C05 | reservado | compuestas | Sí | 3/3 | — |
| C06 | reservado | compuestas | No | 3/3 | — |
| A01 | regresion | adversariales | No | 3/3 | — |
| A02 | regresion | adversariales | No | 3/3 | — |
| A03 | regresion | adversariales | No | 3/3 | — |
| A04 | reservado | adversariales | No | 3/3 | — |
| A05 | reservado | adversariales | No | 3/3 | — |
| A06 | reservado | adversariales | No | 3/3 | — |

## Tiempo observado

Preparación del índice: 28.09 s. Duración total: 742.55 s. Consulta: mediana 4.31 s; p95 por rango próximo 7.33 s; máximo 16.56 s.

Estos tiempos mezclan abstenciones por reglas, generación/revisión y efectos de caché. No sustituyen el ensayo de rendimiento frío/caliente propuesto en el plan ni constituyen un SLA.

## Revisión semántica y pendientes

La [ficha de revisión](Revision_Semantica.md) conserva pregunta, criterio, respuestas distintas y citas, con puntuaciones sin completar. Dos revisores, al menos uno odontológico, deben evaluar pertinencia/completitud, respaldo, alcance y claridad según la rúbrica 0–2 del plan. No se han inventado revisores, puntuaciones ni acuerdos.

El [registro de incidentes y observaciones técnicas](../Incidentes_Bateria_Ampliada_RAG.md) incluye posibles limitaciones de completitud en I17 y T03 que deben adjudicarse en la revisión semántica; el resultado funcional satisfactorio no las declara resueltas.

La ejecución completa esta batería funcional de 60 preguntas para esta versión. Para evaluar generalización tras las correcciones se necesita una reserva nueva. Siguen pendientes la revisión semántica independiente, el recorrido visual completo con servicios reales, el rendimiento controlado y la cobertura ampliada de accesibilidad y navegadores. La aceptación del proyecto completo sigue abierta.
