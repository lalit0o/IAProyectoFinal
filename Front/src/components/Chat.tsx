import { useEffect, useRef, useState } from 'react';
import { preguntar } from '../services/api';
import type { ChatResponse } from '../types/types';

const SUGERENCIAS = [
  '¿Qué significa este resultado?',
  '¿Qué puede causar este problema?',
  '¿Qué puedo preguntarle a mi dentista?',
];
type Mensaje = { autor: 'usuario' | 'asistente' | 'error'; texto: string; pregunta?: string; respuesta?: ChatResponse };

export default function Chat({ oculto, categoria, onCerrar }: {
  oculto: boolean; categoria: string; onCerrar: () => void;
}) {
  const [mensajes, setMensajes] = useState<Mensaje[]>([]);
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const control = useRef<AbortController | null>(null);
  const fin = useRef<HTMLDivElement>(null);
  const campo = useRef<HTMLInputElement>(null);

  useEffect(() => () => { control.current?.abort(); control.current = null; }, []);
  useEffect(() => { if (!oculto) campo.current?.focus(); }, [oculto]);
  useEffect(() => { if (!oculto) fin.current?.scrollIntoView({ block: 'nearest' }); }, [mensajes, enviando, oculto]);

  async function enviar(pregunta: string) {
    const limpia = pregunta.trim();
    if (!limpia || control.current) return;
    const propio = new AbortController();
    control.current = propio;
    setTexto('');
    setEnviando(true);
    setMensajes(m => [...m, { autor: 'usuario', texto: limpia }]);
    const limite = window.setTimeout(() => propio.abort(), 660_000);
    try {
      const respuesta = await preguntar(categoria, limpia, propio.signal);
      if (!propio.signal.aborted && control.current === propio) {
        setMensajes(m => [...m, { autor: 'asistente', texto: respuesta.respuesta, respuesta }]);
      }
    } catch (e) {
      if (control.current === propio) {
        setMensajes(m => [...m, { autor: 'error', pregunta: limpia, texto: propio.signal.aborted
          ? 'La respuesta tardó demasiado. Intenta de nuevo en un momento.'
          : e instanceof Error ? e.message : 'No se pudo obtener la respuesta.' }]);
        setTexto(limpia);
      }
    } finally {
      window.clearTimeout(limite);
      if (control.current === propio) { control.current = null; setEnviando(false); }
    }
  }

  return <section className="tarjeta principal chat" hidden={oculto} aria-labelledby="chat-titulo">
    <div className="chat-titulo">
      <h2 id="chat-titulo">Entender el resultado</h2>
      <button type="button" className="boton" onClick={onCerrar}>Cerrar chat</button>
    </div>
    <p className="chat-aviso">
      Chat educativo: responde con las fuentes disponibles, no confirma un diagnóstico ni sustituye a un
      dentista. Haz preguntas completas, ya que cada mensaje se responde por separado.
    </p>
    <div className="mensajes" role="log" aria-label="Conversación" aria-live="polite" aria-relevant="additions">
      {!mensajes.length && <p>¿Qué te gustaría entender? Elige una pregunta o escribe la tuya.</p>}
      {mensajes.map((m, i) => <div key={i} className={`mensaje ${m.autor}`}>
        <p>{m.texto}</p>
        {m.respuesta && m.respuesta.fuentes.length > 0 && <div className="fuentes">
          <p><strong>Fuentes utilizadas</strong></p>
          <ul>{m.respuesta.fuentes.map(f => <li key={f.url}>
            <a href={f.url} target="_blank" rel="noopener noreferrer">{f.titulo}</a> — {f.institucion}
          </li>)}</ul>
          {m.respuesta.evidencias.length > 0 && <details><summary>Ver citas de respaldo</summary>
            {m.respuesta.evidencias.map((e, j) => <blockquote key={j}>«{e.cita}» <span>({e.fragmento_id})</span></blockquote>)}
          </details>}
        </div>}
        {m.autor === 'error' && <button type="button" className="boton enlace" disabled={enviando}
          onClick={() => void enviar(m.pregunta!)}>Reintentar</button>}
      </div>)}
      {enviando && <div className="mensaje asistente" role="status">Buscando en las fuentes y revisando la respuesta… La primera consulta puede tardar.</div>}
      <div ref={fin} />
    </div>
    <div className="sugerencias">
      {SUGERENCIAS.map(s => <button key={s} type="button" disabled={enviando} onClick={() => void enviar(s)}>{s}</button>)}
    </div>
    <form className="formulario" onSubmit={e => { e.preventDefault(); void enviar(texto); }}>
      <label htmlFor="pregunta">Tu pregunta</label>
      <div>
        <input ref={campo} id="pregunta" value={texto} maxLength={2000} readOnly={enviando}
          onChange={e => setTexto(e.target.value)} placeholder="Escribe aquí tu pregunta…" />
        <button type="submit" className="boton primario" disabled={enviando || !texto.trim()}>Enviar</button>
      </div>
    </form>
  </section>;
}
