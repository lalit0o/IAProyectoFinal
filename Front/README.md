# Frontend dental

Desde `Front/`, instalar respetando el archivo de versiones y arrancar:

```powershell
npx --yes pnpm@10 install --frozen-lockfile
npm run dev
```

La API se ejecuta por separado; ver `Backend/README.md`. Por defecto se usa
`http://localhost:8000`; se puede configurar `VITE_API_URL` antes de arrancar Vite.
Si faltan los pesos del clasificador, la página muestra el error de la API y deja
de esperar. Después del análisis, «Entender el resultado» abre el chat educativo
con la categoría del modelo. El botón permanece junto a la imagen para reabrirlo.
La API debe tener preparadas las dependencias del RAG, E5 y Ollama con Qwen;
consulta las instrucciones de `Backend/README.md`.

El chat muestra respuestas verificadas y sus fuentes, o reconoce que no dispone
de información suficiente. El historial solo se conserva en la pantalla mientras
se mantiene el mismo resultado; cada pregunta se procesa de forma independiente.
Al cambiar, eliminar o volver a analizar la imagen se reinicia el chat.

Comprobaciones:

```powershell
npm run build
npm run lint
```

## Notas de la plantilla React + TypeScript + Vite

This template provides a minimal setup to get React working in Vite with HMR and some ESLint rules.

Currently, two official plugins are available:

- [@vitejs/plugin-react](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react) uses [Oxc](https://oxc.rs)
- [@vitejs/plugin-react-swc](https://github.com/vitejs/vite-plugin-react/blob/main/packages/plugin-react-swc) uses [SWC](https://swc.rs/)

## React Compiler

The React Compiler is not enabled on this template because of its impact on dev & build performances. To add it, see [this documentation](https://react.dev/learn/react-compiler/installation).

## Expanding the ESLint configuration

If you are developing a production application, we recommend updating the configuration to enable type-aware lint rules:

```js
export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...

      // Remove tseslint.configs.recommended and replace with this
      tseslint.configs.recommendedTypeChecked,
      // Alternatively, use this for stricter rules
      tseslint.configs.strictTypeChecked,
      // Optionally, add this for stylistic rules
      tseslint.configs.stylisticTypeChecked,

      // Other configs...
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```

You can also install [eslint-plugin-react-x](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-x) and [eslint-plugin-react-dom](https://github.com/Rel1cx/eslint-react/tree/main/packages/plugins/eslint-plugin-react-dom) for React-specific lint rules:

```js
// eslint.config.js
import reactX from 'eslint-plugin-react-x'
import reactDom from 'eslint-plugin-react-dom'

export default defineConfig([
  globalIgnores(['dist']),
  {
    files: ['**/*.{ts,tsx}'],
    extends: [
      // Other configs...
      // Enable lint rules for React
      reactX.configs['recommended-typescript'],
      // Enable lint rules for React DOM
      reactDom.configs.recommended,
    ],
    languageOptions: {
      parserOptions: {
        project: ['./tsconfig.node.json', './tsconfig.app.json'],
        tsconfigRootDir: import.meta.dirname,
      },
      // other options...
    },
  },
])
```
