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

Guardar el checkpoint en `Backend/oral_disease_model.pth` o indicar otra ruta antes de arrancar:

```powershell
$env:DENTAL_MODEL_PATH = 'D:\ruta\oral_disease_model.pth'
```

El backend lee `input_size`, `normalize_mean` y `normalize_std` del checkpoint y comprueba su arquitectura. Lee el orden de `class_names` o `class_to_idx`; si aparecen ambas, deben coincidir. El checkpoint recuperado incluye `class_names`: Calculus, Caries, Gingivitis, Hypodontia, Tooth Discoloration y Ulcers. Solo se cambia el nombre de salida `Ulcers` a `Mouth Ulcer`, compatible con el RAG; no se cambia su posición. Para checkpoints antiguos sin metadatos se mantienen los valores anteriores del backend, cuyo orden debe confirmarse con quien los entrenó.

## Chat educativo desde los resultados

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
