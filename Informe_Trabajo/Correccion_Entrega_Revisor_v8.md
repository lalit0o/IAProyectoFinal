# Corrección del revisor y preparación de la entrega

Fecha: 8 de diciembre de 2026. Configuración: búsqueda v17, guardia diagnóstica
v2, instrucciones v26, esquema v5, validación literal v2 y revisor v8.

## Incidente y corrección

El recorrido real anterior pasó 23/26 controles. La consulta «Quiero entender
por qué el flúor se menciona al hablar de prevenir caries», con categoría visual
Gingivitis, devolvió 502. La generación recuperaba evidencia de caries y
conservaba la fase temprana, pero el revisor v7 exigía una relación con gingivitis
que el usuario no había solicitado. La repetición HTTP y una ejecución directa
confirmaron ese rechazo. Los tres controles fallidos correspondían a la misma
consulta: respuesta, citas y visualización.

V8 recibe los temas explícitos y la pregunta completa. Cuando existen esos
temas, se omite la categoría visual del contexto del revisor para evitar que
compita con la solicitud; la categoría original sigue disponible en el informe
y en el contrato HTTP. Si no hay un tema explícito, se conserva como contexto.
Los grupos temáticos no implican sinonimia clínica. No se sustituyen citas ni
se eliminan subpreguntas; tampoco se aceptan automáticamente respuestas rechazadas.

## Verificación ejecutada

- 131 pruebas del RAG y 36 del backend: 167 satisfactorias.
- 19/19 controles de transporte aislado, incluidos errores del proveedor,
  rechazo de revisión y recuperación posterior.
- Seis revisiones con Qwen sobre un contexto fijo: dos repeticiones con categoría
  visual distinta, dos con categoría coincidente y dos de una afirmación que
  generalizaba indebidamente el efecto del flúor. Se aceptaron las cuatro
  respuestas respaldadas y se rechazaron ambas afirmaciones sin respaldo.
- Recorrido completo con fotografía, clasificación, API, recuperación y Qwen
  reales: 26/26 controles, seis consultas. No se sustituyeron las API.
- Lint y compilación del frontend satisfactorios en la revisión de entrega.
  El error de conexión conserva su causa original.

El primer intento de repetir el recorrido tras la corrección quedó atascado
antes de enviar la fotografía y se interrumpió; no se cuenta como aprobado.
Se añadieron etapas de diagnóstico y un tiempo máximo de conexión CDP al
ejecutor local. La siguiente ejecución produjo el resultado 26/26 indicado.

Estos resultados son regresiones de desarrollo y controles de integración,
no una evaluación clínica ni una nueva batería independiente. Se conservan
los rechazos y fallos anteriores. El generador y el revisor comparten modelo;
la revisión odontológica profesional sigue pendiente.

## Modelo y reproducibilidad

Se incorporó una excepción específica para `Modelo/oral_disease_model/data.pkl`,
de 60 712 bytes. Los otros archivos del checkpoint extraído ya estaban
versionados, pero sin ese metadato no podía reconstruirse desde una copia nueva.
Los hashes de los 350 archivos coinciden con la procedencia original. No se
entrenó el clasificador ni se alteraron pesos. El `.pth` reconstruido sigue
excluido de Git; el comando está en `Backend/README.md`.

La comprobación desde `git archive` reconstruyó el checkpoint y cargó el
clasificador real. Detectó además que la conversión automática de fin de línea
cambiaba el hash del archivo `version` al exportarlo. Se añadió una regla
`-text` para preservar literalmente todos los archivos del checkpoint extraído.
La comprobación reutiliza el entorno Python instalado: no representa una
instalación completa de dependencias en otro equipo.

Las pruebas, capturas y JSON permanecen como material local según la política
de entrega. Evidencias de esta corrección:

- `final_docker/ChatbotRAG/resultados/correccion_revisor_v8_20261208.json`
- `final_docker/ChatbotRAG/resultados/transporte_revisor_v8_20261208.json`
- `Informe_Trabajo/evidencias/recorrido-foto-real-2026-12-08T22-30-05-926Z/resultado.json`

El artículo distingue el clasificador heredado de la contribución del RAG y
actualiza el revisor vigente a v8. Las baterías históricas conservan sus
versiones; no se atribuyen retroactivamente a esta configuración.
