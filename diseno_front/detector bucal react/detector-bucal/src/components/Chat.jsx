import { useEffect, useRef, useState } from 'react';
import { preguntar } from '../services/api.js';

const SUGERENCIAS = [
  '¿Qué significa este resultado?',
  '¿Qué puede causar este problema?',
  '¿Qué puedo preguntarle a mi dentista?',
];

export default function Chat({ oculto, categoria, mensajes, setMensajes, onCerrar }) {
  const [texto, setTexto] = useState('');
  const [enviando, setEnviando] = useState(false);
  const control = useRef(null);
  const fin = useRef(null);

  useEffect(() => () => control.current?.abort(), []);
  useEffect(() => { fin.current?.scrollIntoView({ block: 'nearest' }); }, [mensajes]);

  async function enviar(pregunta) {
    const limpia = pregunta.trim();
    if (!limpia || enviando) return;
    const propio = new AbortController();
    control.current = propio;
    setTexto('');
    setEnviando(true);
    setMensajes((m) => [...m, { autor: 'usuario', texto: limpia }]);
    try {
      const respuesta = await preguntar(categoria, limpia, propio.signal);
      if (!propio.signal.aborted) setMensajes((m) => [...m, { autor: 'asistente', texto: respuesta }]);
    } catch (e) {
      if (!propio.signal.aborted) {
        console.error(e);
        setMensajes((m) => [...m, { autor: 'error', texto: 'No se pudo obtener la respuesta.', pregunta: limpia }]);
      }
    } finally {
      if (!propio.signal.aborted) setEnviando(false);
    }
  }

  return (
    <section className="tarjeta principal chat" hidden={oculto}>
      <div className="chat-titulo">
        <h2>Entender el resultado</h2>
        <button className="boton" onClick={onCerrar}>Cerrar chat</button>
      </div>
      <p className="chat-aviso">
        Chat educativo: responde con las fuentes disponibles, no confirma un diagnóstico ni sustituye a un
        dentista. Haz preguntas completas, ya que cada mensaje se responde por separado.
      </p>
      <div className="mensajes" aria-live="polite">
        {!mensajes.length && <p>¿Qué te gustaría entender? Elige una pregunta o escribe la tuya.</p>}
        {mensajes.map((m, i) => (
          <div key={i} className={`mensaje ${m.autor}`}>
            {m.texto}
            {m.autor === 'error' && (
              <button className="boton enlace" disabled={enviando} onClick={() => enviar(m.pregunta)}>Reintentar</button>
            )}
          </div>
        ))}
        {enviando && <div className="mensaje asistente">Escribiendo…</div>}
        <div ref={fin} />
      </div>
      <div className="sugerencias">
        {SUGERENCIAS.map((s) => (
          <button key={s} disabled={enviando} onClick={() => enviar(s)}>{s}</button>
        ))}
      </div>
      <form className="formulario" onSubmit={(e) => { e.preventDefault(); enviar(texto); }}>
        <label htmlFor="pregunta">Tu pregunta</label>
        <div>
          <input id="pregunta" value={texto} onChange={(e) => setTexto(e.target.value)} placeholder="Escribe aquí tu pregunta…" />
          <button className="boton primario" disabled={enviando || !texto.trim()}>Enviar</button>
        </div>
      </form>
    </section>
  );
}
