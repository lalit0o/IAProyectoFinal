import { useEffect, useRef, useState } from 'react';
import type { ChangeEvent, MouseEvent } from 'react';
import './App.css';
import Modal from './components/Modal';
import ModalResultado from './components/ModalResultado';
import ChatResultado from './components/ChatResultado';
import type { ApiResponse } from './types/types';

export default function App() {
  const [modal, setModal] = useState(true);
  const [imagen, setImagen] = useState<File | null>(null);
  const [preview, setPreview] = useState<string | null>(null);
  const [data, setData] = useState<ApiResponse | null>(null);
  const [isSubmit, setIsSubmit] = useState(false);
  const [modalRes, setModalRes] = useState(false);
  const [chatAbierto, setChatAbierto] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const analisis = useRef<AbortController | null>(null);

  useEffect(() => () => { analisis.current?.abort(); }, []);
  useEffect(() => () => { if (preview) URL.revokeObjectURL(preview); }, [preview]);

  function reiniciarResultado() {
    analisis.current?.abort();
    analisis.current = null;
    setData(null);
    setModalRes(false);
    setChatAbierto(false);
    setError(null);
    setIsSubmit(false);
  }

  function handleChange(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    reiniciarResultado();
    setImagen(file);
    setPreview(URL.createObjectURL(file));
    e.target.value = '';
  }

  function handleEliminar() {
    reiniciarResultado();
    setImagen(null);
    setPreview(null);
  }

  async function handleSubmit(e: MouseEvent<HTMLButtonElement>) {
    e.preventDefault();
    if (!imagen || isSubmit) return;
    reiniciarResultado();
    const controller = new AbortController();
    analisis.current = controller;
    setIsSubmit(true);
    const formData = new FormData();
    formData.append('file', imagen);
    try {
      const base = (import.meta.env.VITE_API_URL || 'http://localhost:8000').replace(/\/$/, '');
      const res = await fetch(`${base}/predecir/`, { method: 'POST', body: formData, signal: controller.signal });
      const salida = await res.json();
      if (!res.ok) throw new Error(typeof salida.detail === 'string' ? salida.detail : 'No se pudo analizar la imagen.');
      if (analisis.current !== controller) return;
      setData(salida);
      setModalRes(true);
    } catch (fallo) {
      if (analisis.current === controller && !controller.signal.aborted)
        setError(fallo instanceof Error ? fallo.message : 'No se pudo conectar con el servidor.');
    } finally {
      if (analisis.current === controller) {
        analisis.current = null;
        setIsSubmit(false);
      }
    }
  }

  function abrirChat() { setModalRes(false); setChatAbierto(true); }
  const boton = 'rounded-lg bg-blue-700 px-6 py-2 font-semibold text-white shadow-md hover:bg-blue-800 disabled:opacity-50';

  return <>
    <div className="min-h-screen bg-white text-slate-900">
      <main className="flex flex-col items-center gap-10 px-6 py-10">
        {error && <p role="alert" className="text-red-700">{error}</p>}
        <div className="flex w-full max-w-5xl flex-col items-center gap-6 rounded-[40px] border-4 border-dashed border-blue-300 bg-blue-100 px-6 py-12 shadow-xl">
          <p className="text-center text-2xl font-bold">Para empezar, sube una imagen</p>
          <label className={`${boton} cursor-pointer`}>Subir Imagen
            <input type="file" accept="image/*" className="sr-only" onChange={handleChange} />
          </label>
        </div>
        {preview && <div className="flex w-full max-w-5xl flex-col items-center gap-4 rounded-[40px] border-4 border-dashed border-blue-400 bg-blue-100 p-6">
          <h1 className="text-2xl font-bold">Imagen subida</h1>
          <img className="max-h-96 max-w-full rounded-2xl object-contain" src={preview} alt="Imagen dental seleccionada" width={400} height={400} />
          <div className="flex flex-wrap justify-center gap-4">
            <button type="button" className={boton} disabled={isSubmit} onClick={handleSubmit}>Analizar Imagen</button>
            <button type="button" className={boton} onClick={handleEliminar}>Eliminar Imagen</button>
          </div>
          {isSubmit && <p role="status">Analizando imagen…</p>}
          {data && <div className="flex flex-wrap justify-center gap-3">
            <button type="button" className="rounded-lg border border-blue-700 px-5 py-2" onClick={() => setModalRes(true)}>Ver resultado</button>
            <button type="button" className={boton} onClick={abrirChat}>Entender el resultado</button>
          </div>}
        </div>}
      </main>
    </div>
    {modal && <Modal setModal={setModal} />}
    {data && modalRes && <ModalResultado data={data} setModal={setModalRes} entender={abrirChat} />}
    {data && <ChatResultado categoria={data.diagnostico} abierto={chatAbierto} cerrar={() => setChatAbierto(false)} />}
  </>;
}
