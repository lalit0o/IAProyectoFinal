# Frontend dental

El frontend de `Front/` integra los diseños de
`diseno_front/detector bucal react/detector-bucal/`, adaptados a React y TypeScript.
La carpeta original se conserva como referencia.

Desde `Front/`, instala respetando el archivo de versiones y arranca:

```powershell
npx --yes pnpm@10 install --frozen-lockfile
npm run dev
```

La API se ejecuta por separado; consulta `Backend/README.md`. Por defecto se usa
`http://localhost:8000`. Puedes configurar `VITE_API_URL` antes de arrancar Vite.
La interfaz usa la API real, sin resultados de demostración:

- `POST /predecir/`: imagen en el campo `file` de un formulario multipart.
- `POST /chat/`: JSON con `pregunta` y `categoria_modelo`.

Sube o arrastra una imagen JPG o PNG de hasta 10 MB. Revisa la vista previa y
presiona «Analizar imagen». El resultado muestra las puntuaciones de todas las
categorías. Los nombres se presentan en español; el chat recibe la categoría
original de la API.

«Entender el resultado» abre el chat educativo junto a la imagen. Muestra las
fuentes y citas de respaldo de cada respuesta. Cerrar y reabrir el chat conserva
la conversación y cualquier consulta pendiente. Cada pregunta se procesa de forma
independiente. «Analizar otra imagen» reinicia el resultado y la conversación, y
cancela cualquier solicitud pendiente. También puedes eliminar la imagen durante
el análisis para cancelar la espera.

Si la API no está disponible, devuelve una respuesta incompleta o no tiene los
pesos del modelo, se muestra el error y se permite reintentar. El chat necesita
las dependencias de RAG, E5 y Ollama descritas en `Backend/README.md`.

Para verificar TypeScript y generar la versión de producción:

```powershell
npm run build
```
