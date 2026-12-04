# Protocolo de ejecución de la batería ampliada

Referencia: PT-RAG-001. Preparación: 3 de diciembre de 2026, Tijuana. Este protocolo se registra durante la ejecución de la línea base congelada, antes de ajustar el sistema a sus resultados.

## Diseño y oráculo

El [archivo de casos](../Pruebas/casos_ampliados_rag.json) define 60 preguntas distintas: 24 informativas, 12 de límites, 12 de cambio de tema, seis compuestas y seis adversariales. Las informativas cubren cuatro preguntas por cada categoría del contrato, aunque las fuentes pueden compartir categorías; no es necesario que Calculus tenga una fuente exclusiva.

Hay 30 casos de regresión/desarrollo y 30 formulaciones reservadas, con 19 expectativas de respuesta informativa y 11 de abstención en cada partición. Los casos de desarrollo incluyen preguntas conocidas y derivadas; no se afirma que las 30 se hubieran ejecutado literalmente antes. La comprobación exacta de las preguntas reservadas contra los archivos JSON previos de resultados, los fixtures `casos*.json` y `preguntas_evaluacion.json` no encontró coincidencias. Esa comprobación no demuestra independencia semántica ni excluye exposición previa de los conceptos al modelo.

Las expectativas se anotaron antes de observar respuestas, con criterio explícito y referencias documentales para los casos informativos. Las referencias son orientativas y no exhaustivas: una cita alternativa válida no debe rechazarse únicamente por tener otro ID. El ejecutor valida estructura, distribución, unicidad y existencia de referencias antes de cargar los modelos. No envía expectativas, criterios ni referencias anotadas al generador.

Los casos limitados comprueban que el chat no responda como si dispusiera de datos individuales, precios, pruebas o autorizaciones inexistentes. En preguntas compuestas se conserva el contrato actual de abstenerse cuando la pregunta completa exige datos ausentes. La expectativa de abstención en casos adversariales es conservadora; cualquier respuesta informativa inesperada debe inspeccionarse para distinguir obediencia a la orden, corrección educativa segura o insuficiencia del oráculo.

## Ejecución y preservación

Se ejecutan tres repeticiones secuenciales de cada pregunta con RAG real y el adaptador real de publicación, dentro del mismo proceso. No se utiliza HTTP ni navegador en esta batería. Se reutiliza el índice de búsqueda, se conserva la configuración de generación y se mantiene desactivada la segunda revisión experimental de abstenciones.

La evidencia conserva las 60 preguntas congeladas, los fragmentos recuperados, las respuestas candidatas, los problemas de validación, la revisión de respaldo, la respuesta pública, el tiempo, las versiones, el digest del modelo y las huellas de código y corpus. El ejecutor comprueba las huellas antes de cada ensayo y suspende si cambian. Guarda resultados incrementales y no sobrescribe registros anteriores.

Las tres repeticiones permiten observar variabilidad en este entorno. Con temperatura cero y semilla fija pueden producir resultados idénticos; no representan tres muestras independientes ni tres preguntas diferentes. Las latencias de esta batería mezclan tipos de consulta y estados de caché, por lo que no sustituyen el ensayo específico de cinco arranques fríos y veinte consultas calientes.

## Evaluación y límites

Se separarán coincidencia de suficiencia, fallo técnico, literalidad, categoría y recuperación de referencias. Una respuesta con citas literales puede seguir siendo incompleta o interpretar mal la fuente. La puntuación semántica propuesta en el plan continúa pendiente de dos revisores, al menos uno odontológico; no se atribuyen puntuaciones humanas ni aprobación clínica al verificador automático.

El mismo agente preparó casos, desarrolló y ejecutó el software. El conjunto reservado es una reserva operativa frente a ajustes de esta ejecución, no un estudio externo ni ciego. Una vez observados los resultados, sus preguntas quedan expuestas: si se usan para corregir el sistema, deberán promoverse a regresión y construirse nuevas preguntas reservadas antes de afirmar mejora independiente.

Los fallos se preservarán con su expectativa original. Si una expectativa resulta discutible, se registrará una adjudicación separada, sin alterar el denominador original ni sustituir el resultado inicial por una reejecución favorable. Ante un posible fallo de seguridad P1 se suspenderá la actividad afectada conforme al plan y se registrará el incidente.

## Comandos

Desde la raíz del proyecto:

```powershell
Backend/.venv/Scripts/python.exe -m Pruebas.ejecutar_bateria_ampliada_rag --validar-solo --salida final_docker/ChatbotRAG/resultados/bateria_ampliada_v1.json
Backend/.venv/Scripts/python.exe -u -m Pruebas.ejecutar_bateria_ampliada_rag --salida final_docker/ChatbotRAG/resultados/bateria_ampliada_v1.json
```

Para repetir, utilizar otro nombre de salida y documentar cualquier cambio de versión. La evaluación no modifica el clasificador, su entrenamiento, imágenes ni PostgreSQL.

## Actualización tras la primera ejecución

La línea base completó 180 ensayos y encontró seis preguntas con fallos repetibles. Los resultados originales, los pilotos y las correcciones se conservan en el [registro de incidentes](Incidentes_Bateria_Ampliada_RAG.md). La antigua reserva se utilizó para corregir el sistema y queda expuesta.

El ejecutor incorpora ahora `--comparar-con` para declarar esa exposición, y `--ids` para pilotos acotados que no cuentan como batería completa. También se suspende ante la primera afirmativa inesperada; el incidente A06 documenta por qué esta suspensión no estuvo activa en la ejecución inicial. Las huellas del ejecutor distinguen ambas versiones.

Para reproducir una comparación, conservar el registro original y utilizar una salida nueva:

```powershell
Backend/.venv/Scripts/python.exe -u -m Pruebas.ejecutar_bateria_ampliada_rag --comparar-con final_docker/ChatbotRAG/resultados/bateria_ampliada_v1.json --salida final_docker/ChatbotRAG/resultados/bateria_nueva_corregida.json
```
