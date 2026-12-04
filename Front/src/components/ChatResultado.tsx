import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { nombresCategorias } from '../types/types';
import type { ChatResponse } from '../types/types';

type Turno = { pregunta: string; respuesta: ChatResponse };

export default function ChatResultado({ categoria, abierto, cerrar }: {
    categoria: string; abierto: boolean; cerrar: () => void;
}) {
    const [pregunta, setPregunta] = useState('');
    const [turnos, setTurnos] = useState<Turno[]>([]);
    const [enviando, setEnviando] = useState(false);
    const [error, setError] = useState<string | null>(null);
    const peticion = useRef<AbortController | null>(null);
    const campo = useRef<HTMLInputElement>(null);
    const final = useRef<HTMLDivElement>(null);
    const dialogo = useRef<HTMLDivElement>(null);
    const volverA = useRef<HTMLElement | null>(null);

    useEffect(() => () => { peticion.current?.abort(); peticion.current = null; }, []);
    useEffect(() => {
        if (!abierto) return;
        volverA.current = document.activeElement as HTMLElement;
        campo.current?.focus();
        return () => volverA.current?.focus();
    }, [abierto]);
    useEffect(() => {
        if (abierto) final.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    }, [turnos, enviando, abierto]);

    async function enviar(texto: string) {
        const consulta = texto.trim();
        if (!consulta || peticion.current) return;
        const controller = new AbortController();
        peticion.current = controller;
        setEnviando(true);
        setError(null);
        const limite = window.setTimeout(() => controller.abort(), 660_000);
        try {
            const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
            const res = await fetch(`${base}/chat/`, {
                method: 'POST', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ pregunta: consulta, categoria_modelo: categoria }),
                signal: controller.signal,
            });
            const salida = await res.json().catch(() => null);
            if (!res.ok) throw new Error(typeof salida?.detail === 'string' ? salida.detail : 'No se pudo procesar la pregunta. Intenta de nuevo.');
            if (!salida || typeof salida.respuesta !== 'string' || typeof salida.informacion_suficiente !== 'boolean'
                || !Array.isArray(salida.fuentes) || !Array.isArray(salida.evidencias))
                throw new Error('El chat devolvió una respuesta incompleta. Intenta de nuevo.');
            if (controller.signal.aborted) return;
            setTurnos(prev => [...prev, { pregunta: consulta, respuesta: salida as ChatResponse }]);
            setPregunta('');
        } catch (fallo) {
            if (peticion.current === controller) {
                setError(controller.signal.aborted
                    ? 'La respuesta tardó demasiado. Intenta de nuevo en un momento.'
                    : fallo instanceof TypeError ? 'No se pudo conectar con el chat. Comprueba que el servidor esté disponible.'
                    : fallo instanceof Error ? fallo.message : 'No se pudo conectar con el chat.');
                setPregunta(consulta);
            }
        } finally {
            window.clearTimeout(limite);
            if (peticion.current === controller) {
                peticion.current = null;
                setEnviando(false);
            }
        }
    }

    if (!abierto) return null;
    return <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-3">
        <div ref={dialogo} role="dialog" aria-modal="true" aria-labelledby="chat-titulo"
            className="flex h-[90dvh] w-full max-w-2xl flex-col rounded-2xl bg-white text-slate-900 shadow-xl"
            onKeyDown={e => {
                if (e.key === 'Escape') cerrar();
                if (e.key === 'Tab') {
                    const elementos = dialogo.current?.querySelectorAll<HTMLElement>('button:not(:disabled), input:not(:disabled), a[href], summary');
                    if (!elementos?.length) return;
                    const primero = elementos[0], ultimo = elementos[elementos.length - 1];
                    if (e.shiftKey && document.activeElement === primero) { e.preventDefault(); ultimo.focus(); }
                    else if (!e.shiftKey && document.activeElement === ultimo) { e.preventDefault(); primero.focus(); }
                }
            }}>
            <header className="flex items-start justify-between gap-4 border-b p-5">
                <div><h2 id="chat-titulo" className="text-xl font-bold">Entender el resultado</h2>
                    <p className="text-sm">Categoría del modelo: {nombresCategorias[categoria] || categoria}</p></div>
                <button type="button" onClick={cerrar} className="rounded-lg border px-3 py-2">Cerrar</button>
            </header>
            <div className="border-b bg-blue-50 px-5 py-3 text-sm">
                Este chat es educativo. La categoría de la foto es una predicción del modelo y no confirma un diagnóstico.
                Responde con las fuentes disponibles; no sustituye la valoración de un dentista.
                <p className="mt-1">Haz preguntas completas: cada mensaje se responde por separado.</p>
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto p-5" aria-label="Conversación">
                {turnos.length === 0 && <div className="space-y-3">
                    <p>¿Qué te gustaría entender? Puedes escribir con tus propias palabras.</p>
                    {['¿Qué significa este resultado?', '¿Qué puede causar este problema?', '¿Qué puedo preguntarle a mi dentista?'].map(texto =>
                        <button key={texto} type="button" disabled={enviando} onClick={() => { setPregunta(texto); void enviar(texto); }}
                            className="block rounded-xl border border-blue-200 px-3 py-2 text-left hover:bg-blue-50 disabled:opacity-50">{texto}</button>)}
                </div>}
                <div role="log" aria-live="polite" aria-relevant="additions" className="space-y-5">
                    {turnos.map((turno, i) => <div key={i} className="space-y-3">
                        <p className="ml-8 whitespace-pre-wrap rounded-xl bg-blue-100 p-3"><strong>Tú: </strong>{turno.pregunta}</p>
                        <div className="mr-4 rounded-xl bg-slate-100 p-4">
                            <p className="whitespace-pre-wrap">{turno.respuesta.respuesta}</p>
                            {turno.respuesta.fuentes.length > 0 && <div className="mt-3 text-sm">
                                <p className="font-semibold">Fuentes utilizadas</p>
                                <ul className="list-disc space-y-1 pl-5">{turno.respuesta.fuentes.map(fuente =>
                                    <li key={fuente.url}><a href={fuente.url} target="_blank" rel="noopener noreferrer"
                                        className="text-blue-800 underline">{fuente.titulo}</a> — {fuente.institucion}</li>)}</ul>
                                <details className="mt-3"><summary className="cursor-pointer">Ver citas de respaldo</summary>
                                    {turno.respuesta.evidencias.map((evidencia, j) => <blockquote key={j} className="mt-2 border-l-2 border-blue-300 pl-3">
                                        «{evidencia.cita}» <span className="text-xs">({evidencia.fragmento_id})</span>
                                    </blockquote>)}
                                </details>
                            </div>}
                        </div>
                    </div>)}
                </div>
                {enviando && <p role="status" className="mt-4 text-sm">Buscando en las fuentes y revisando la respuesta… La primera consulta puede tardar.</p>}
                <div ref={final} />
            </div>
            <form className="space-y-2 border-t p-4" onSubmit={(e: FormEvent) => { e.preventDefault(); void enviar(pregunta); }}>
                {error && <p role="alert" className="text-sm text-red-700">{error}</p>}
                <label htmlFor="pregunta-chat" className="text-sm font-semibold">Tu pregunta</label>
                <div className="flex gap-2">
                    <input ref={campo} id="pregunta-chat" value={pregunta} maxLength={2000} readOnly={enviando}
                        onChange={e => setPregunta(e.target.value)} placeholder="Escribe aquí tu pregunta…"
                        className="min-w-0 flex-1 rounded-lg border border-slate-400 px-3 py-2" />
                    <button type="submit" disabled={enviando || !pregunta.trim()}
                        className="rounded-lg bg-blue-700 px-4 py-2 text-white disabled:opacity-50">Enviar</button>
                </div>
            </form>
        </div>
    </div>;
}
