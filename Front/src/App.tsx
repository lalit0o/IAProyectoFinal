import { useEffect, useRef, useState } from 'react';
import Header from './components/Header';
import Subida from './components/Subida';
import PanelImagen from './components/PanelImagen';
import Resultado from './components/Resultado';
import Chat from './components/Chat';
import { analizarImagen } from './services/api';
import type { Fase, Prediccion } from './types/types';
import './App.css';

export default function App() {
  const [archivo, setArchivo] = useState<File | null>(null);
  const [url, setUrl] = useState('');
  const [fase, setFase] = useState<Fase>('inicio');
  const [predicciones, setPredicciones] = useState<Prediccion[]>([]);
  const [error, setError] = useState('');
  const peticion = useRef<AbortController | null>(null);

  useEffect(() => () => { peticion.current?.abort(); peticion.current = null; }, []);
  useEffect(() => () => { if (url) URL.revokeObjectURL(url); }, [url]);

  function elegir(nuevo: File) {
    peticion.current?.abort();
    peticion.current = null;
    setArchivo(nuevo);
    setUrl(URL.createObjectURL(nuevo));
    setPredicciones([]);
    setError('');
    setFase('imagen');
  }

  function reiniciar() {
    peticion.current?.abort();
    peticion.current = null;
    setArchivo(null);
    setUrl('');
    setPredicciones([]);
    setError('');
    setFase('inicio');
  }

  async function analizar() {
    if (!archivo || peticion.current) return;
    const control = new AbortController();
    peticion.current = control;
    setError('');
    setPredicciones([]);
    setFase('analizando');
    try {
      const lista = await analizarImagen(archivo, control.signal);
      if (control.signal.aborted || peticion.current !== control) return;
      setPredicciones(lista);
      setFase('resultado');
    } catch (e) {
      if (control.signal.aborted || peticion.current !== control) return;
      setError(e instanceof Error ? e.message : 'No pudimos analizar la imagen. Inténtalo de nuevo.');
      setFase('imagen');
    } finally {
      if (peticion.current === control) peticion.current = null;
    }
  }

  const paso = fase === 'inicio' ? 0 : fase === 'imagen' || fase === 'analizando' ? 1 : 2;
  const conResultado = fase === 'resultado' || fase === 'chat';

  return <>
    <Header paso={paso} />
    <main className="contenido">
      {fase === 'inicio' ? <Subida onElegir={elegir} /> : <div className="columnas">
        <PanelImagen url={url} compacta={conResultado} fase={fase} predicciones={predicciones}
          onAnalizar={() => void analizar()} onReiniciar={reiniciar} />
        {fase === 'imagen' && <section className="tarjeta principal centrada">
          <h2>Imagen lista para analizar</h2>
          <p className="suave">Revisa que la foto se vea nítida y presiona «Analizar imagen».</p>
          {error && <p className="error" role="alert">{error}</p>}
        </section>}
        {fase === 'analizando' && <section className="tarjeta principal centrada" role="status">
          <div className="girando" /><p><strong>Analizando tu imagen…</strong></p>
        </section>}
        {fase === 'resultado' && <Resultado predicciones={predicciones} onEntender={() => setFase('chat')} />}
        {conResultado && <Chat oculto={fase !== 'chat'} categoria={predicciones[0].categoria}
          onCerrar={() => setFase('resultado')} />}
      </div>}
    </main>
  </>;
}
