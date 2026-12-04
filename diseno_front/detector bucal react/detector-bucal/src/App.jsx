import { useEffect, useRef, useState } from 'react';
import Header from './components/Header.jsx';
import Subida from './components/Subida.jsx';
import PanelImagen from './components/PanelImagen.jsx';
import Resultado from './components/Resultado.jsx';
import Chat from './components/Chat.jsx';
import { analizarImagen, MODO_DEMO } from './services/api.js';

export default function App() {
  const [archivo, setArchivo] = useState(null);
  const [url, setUrl] = useState('');
  const [fase, setFase] = useState('inicio'); // inicio | imagen | analizando | resultado | chat
  const [predicciones, setPredicciones] = useState([]);
  const [mensajes, setMensajes] = useState([]);
  const [error, setError] = useState('');
  const peticion = useRef(null);

  useEffect(() => {
    if (!archivo) return;
    const nueva = URL.createObjectURL(archivo);
    setUrl(nueva);
    return () => URL.revokeObjectURL(nueva);
  }, [archivo]);

  function elegir(nuevo) {
    setArchivo(nuevo);
    setError('');
    setFase('imagen');
  }

  function reiniciar() {
    if (mensajes.length && !window.confirm('Se borrarán el resultado y la conversación. ¿Continuar?')) return;
    peticion.current?.abort();
    setArchivo(null);
    setUrl('');
    setPredicciones([]);
    setMensajes([]);
    setError('');
    setFase('inicio');
  }

  async function analizar() {
    const control = new AbortController();
    peticion.current = control;
    setError('');
    setFase('analizando');
    try {
      const lista = await analizarImagen(archivo, control.signal);
      if (control.signal.aborted) return;
      setPredicciones([...lista].sort((a, b) => b.puntuacion - a.puntuacion));
      setFase('resultado');
    } catch (e) {
      if (control.signal.aborted) return;
      console.error(e);
      setError('No pudimos analizar la imagen. Inténtalo de nuevo.');
      setFase('imagen');
    }
  }

  const paso = fase === 'inicio' ? 0 : fase === 'imagen' || fase === 'analizando' ? 1 : 2;
  const conResultado = fase === 'resultado' || fase === 'chat';

  return (
    <>
      <Header paso={paso} />
      <main className="contenido">
        {MODO_DEMO && (
          <p className="aviso-demo">Modo demostración: los resultados son de ejemplo y no analizan tu foto.</p>
        )}
        {fase === 'inicio' ? (
          <Subida onElegir={elegir} />
        ) : (
          <div className="columnas">
            <PanelImagen
              url={url}
              compacta={conResultado}
              fase={fase}
              predicciones={predicciones}
              onAnalizar={analizar}
              onReiniciar={reiniciar}
            />
            {fase === 'imagen' && (
              <section className="tarjeta principal centrada">
                <h2>Imagen lista para analizar</h2>
                <p className="suave">Revisa que la foto se vea nítida y presiona «Analizar imagen».</p>
                {error && <p className="error" role="alert">{error}</p>}
              </section>
            )}
            {fase === 'analizando' && (
              <section className="tarjeta principal centrada" role="status">
                <div className="girando" />
                <p><strong>Analizando tu imagen…</strong></p>
              </section>
            )}
            {fase === 'resultado' && <Resultado predicciones={predicciones} onEntender={() => setFase('chat')} />}
            {/* El chat permanece montado para no perder respuestas al cerrarlo */}
            {conResultado && (
              <Chat
                oculto={fase !== 'chat'}
                categoria={predicciones[0].nombre}
                mensajes={mensajes}
                setMensajes={setMensajes}
                onCerrar={() => setFase('resultado')}
              />
            )}
          </div>
        )}
      </main>
    </>
  );
}
