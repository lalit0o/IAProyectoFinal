# Detección de enfermedades bucales (React + Vite)

Requiere Node.js 20.19 o superior (o 22.12 o superior).

```bash
npm install
npm run dev
```

## Conectar tu backend
1. Copia `.env.example` como `.env` y escribe `VITE_API_URL` (ej. `http://localhost:8000`).
2. Ajusta `src/services/api.js` a tus rutas y respuestas. Formato supuesto:
   - `POST /predict` (multipart, campo `file`) → `{ "predictions": [{ "label": "Caries", "score": 7.38 }] }` (0 a 100)
   - `POST /chat` (`{ "category": "...", "question": "..." }`) → `{ "answer": "..." }`
3. Reinicia `npm run dev`. Tu backend debe permitir CORS desde la dirección de la página.

Sin `VITE_API_URL`, `npm run dev` usa un modo demostración con datos de ejemplo.
La versión publicada (`npm run build`) nunca usa datos de ejemplo.

No pongas claves secretas en variables `VITE_`: quedan visibles en el navegador.
