// ÚNICO archivo que necesitas adaptar para conectar tu backend.
const API_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');

// El modo demostración solo existe en desarrollo: nunca en la versión publicada.
export const MODO_DEMO = import.meta.env.DEV && !API_URL;

const espera = (ms) => new Promise((r) => setTimeout(r, ms));

async function pedir(ruta, opciones) {
  if (!API_URL) throw new Error('Falta configurar VITE_API_URL.');
  const res = await fetch(API_URL + ruta, opciones);
  if (!res.ok) throw new Error(`El servidor respondió con error ${res.status}.`);
  return res.json();
}

/**
 * Debe devolver: [{ nombre: 'Caries', puntuacion: 7.38 }, ...]
 * con puntuaciones de 0 a 100.
 */
export async function analizarImagen(archivo, signal) {
  if (MODO_DEMO) {
    await espera(1500);
    return [
      { nombre: 'Decoloración dental', puntuacion: 41.95 },
      { nombre: 'Gingivitis', puntuacion: 26.89 },
      { nombre: 'Sarro dental', puntuacion: 13.78 },
      { nombre: 'Hipodoncia', puntuacion: 9.3 },
      { nombre: 'Caries', puntuacion: 7.38 },
      { nombre: 'Úlcera bucal', puntuacion: 0.7 },
    ];
  }
  const datos = new FormData();
  datos.append('file', archivo); // cambia 'file' si tu backend usa otro nombre
  const json = await pedir('/predict', { method: 'POST', body: datos, signal });
  // Ajusta esta conversión al formato de tu respuesta.
  const lista = json.predictions.map((p) => ({ nombre: p.label, puntuacion: Number(p.score) }));
  if (!lista.length || lista.some((p) => !Number.isFinite(p.puntuacion))) {
    throw new Error('La respuesta del modelo no tiene el formato esperado.');
  }
  return lista;
}

/** Debe devolver el texto de la respuesta. */
export async function preguntar(categoria, pregunta, signal) {
  if (MODO_DEMO) {
    await espera(900);
    return 'Respuesta de demostración. Conecta tu asistente en src/services/api.js.';
  }
  const json = await pedir('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ category: categoria, question: pregunta }),
    signal,
  });
  if (typeof json.answer !== 'string') throw new Error('Respuesta del chat no válida.');
  return json.answer;
}
