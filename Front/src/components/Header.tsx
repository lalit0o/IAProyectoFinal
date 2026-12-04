const PASOS = ['Subir', 'Analizar', 'Resultado'];

export default function Header({ paso }: { paso: number }) {
  return (
    <header className="cabecera">
      <div className="cabecera-contenido">
        <div className="marca">
          <div className="logo">
            <svg width="28" height="28" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
              <path d="M7.5 2.5C4.5 2.5 3 5 3 7.8c0 2.4 1.2 3.7 1.7 6 .6 2.7.8 7.7 2.8 7.7 2.2 0 1.6-6 4.5-6s2.3 6 4.5 6c2 0 2.2-5 2.8-7.7.5-2.3 1.7-3.6 1.7-6 0-2.8-1.5-5.3-4.5-5.3-2 0-2.8 1.2-4.5 1.2S9.5 2.5 7.5 2.5z" />
            </svg>
          </div>
          <div>
            <h1>Detección de enfermedades bucales</h1>
            <p>Mediante imágenes utilizando redes neuronales convolucionales y un sistema de generación aumentada por recuperación (RAG)</p>
          </div>
        </div>
        <ol className="pasos" aria-label="Progreso">
          {PASOS.map((texto, i) => (
            <li key={texto} className={i <= paso ? 'activo' : ''} aria-current={i === paso ? 'step' : undefined}>
              <span>{i + 1}</span>
              {texto}
            </li>
          ))}
        </ol>
      </div>
    </header>
  );
}
