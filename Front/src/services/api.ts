import { nombresCategorias } from '../types/types';
import type { ApiResponse, ChatResponse, Prediccion } from '../types/types';

const API_URL = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');

async function pedir(ruta: string, opciones: RequestInit): Promise<unknown> {
  let res: Response;
  try {
    res = await fetch(API_URL + ruta, opciones);
  } catch (error) {
    if (error instanceof TypeError) throw new Error('No se pudo conectar con el servidor. Comprueba que esté disponible.', { cause: error });
    throw error;
  }
  const json = await res.json().catch(() => null);
  if (!res.ok) throw new Error(typeof json?.detail === 'string' ? json.detail : 'No se pudo procesar la solicitud. Intenta de nuevo.');
  return json;
}

export async function analizarImagen(archivo: File, signal: AbortSignal): Promise<Prediccion[]> {
  const datos = new FormData();
  datos.append('file', archivo);
  const json = await pedir('/predecir/', { method: 'POST', body: datos, signal }) as ApiResponse | null;
  if (!json || typeof json.diagnostico !== 'string' || !Array.isArray(json.probabilidades) || !json.probabilidades.length
    || json.probabilidades.some(p => typeof p.nombre !== 'string' || typeof p.probabilidad !== 'number'
      || !Number.isFinite(p.probabilidad) || p.probabilidad < 0 || p.probabilidad > 100)) {
    throw new Error('La respuesta del modelo no tiene el formato esperado. Intenta de nuevo.');
  }
  return json.probabilidades.map(p => ({ categoria: p.nombre, nombre: nombresCategorias[p.nombre] || p.nombre, puntuacion: p.probabilidad }))
    .sort((a, b) => b.puntuacion - a.puntuacion
      || Number(b.categoria === json.diagnostico) - Number(a.categoria === json.diagnostico));
}

export async function preguntar(categoria: string, pregunta: string, signal: AbortSignal): Promise<ChatResponse> {
  const json = await pedir('/chat/', {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ pregunta, categoria_modelo: categoria }), signal,
  }) as ChatResponse | null;
  if (!json || typeof json.respuesta !== 'string' || typeof json.informacion_suficiente !== 'boolean'
    || !Array.isArray(json.fuentes) || !Array.isArray(json.evidencias)) {
    throw new Error('El chat devolvió una respuesta incompleta. Intenta de nuevo.');
  }
  return json;
}
