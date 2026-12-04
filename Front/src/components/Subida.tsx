import { useRef, useState } from 'react';

const TIPOS = ['image/jpeg', 'image/png'];
const MAX_MB = 10; // ajusta según tu backend

export default function Subida({ onElegir }: { onElegir: (archivo: File) => void }) {
  const entrada = useRef<HTMLInputElement>(null);
  const [encima, setEncima] = useState(false);
  const [error, setError] = useState('');

  function revisar(archivo?: File) {
    if (!archivo) return;
    if (!TIPOS.includes(archivo.type)) return setError('Formato no válido. Usa una imagen JPG o PNG.');
    if (archivo.size > MAX_MB * 1024 * 1024) return setError(`La imagen supera los ${MAX_MB} MB.`);
    onElegir(archivo);
  }

  return (
    <section className="tarjeta">
      <div
        className={`zona ${encima ? 'encima' : ''}`}
        onDragOver={(e) => { e.preventDefault(); setEncima(true); }}
        onDragLeave={(e) => { if (!e.currentTarget.contains(e.relatedTarget as Node | null)) setEncima(false); }}
        onDrop={(e) => { e.preventDefault(); setEncima(false); revisar(e.dataTransfer.files[0]); }}
      >
        <svg width="52" height="52" viewBox="0 0 24 24" fill="none" stroke="#1668c7" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M12 16V4M7 9l5-5 5 5M4 16v4h16v-4" />
        </svg>
        <h2>Para empezar, sube una imagen</h2>
        <p className="suave">Arrastra tu foto aquí o selecciónala desde tu dispositivo (JPG o PNG)</p>
        <button className="boton primario" onClick={() => entrada.current?.click()}>Subir imagen</button>
        <input
          ref={entrada}
          type="file"
          accept={TIPOS.join(',')}
          hidden
          onChange={(e) => { revisar(e.target.files?.[0]); e.target.value = ''; }}
        />
        {error && <p className="error" role="alert">{error}</p>}
      </div>
      <p className="nota">El resultado es una predicción del modelo y no sustituye la valoración de un dentista.</p>
    </section>
  );
}
