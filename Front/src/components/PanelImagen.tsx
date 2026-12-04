import type { Fase, Prediccion } from '../types/types';
import { useState } from 'react';
import { porcentaje, UMBRAL } from '../formato';

export default function PanelImagen({ url, compacta, fase, predicciones, onAnalizar, onReiniciar }: { url: string; compacta: boolean; fase: Fase; predicciones: Prediccion[]; onAnalizar: () => void; onReiniciar: () => void }) {
  const [ampliada, setAmpliada] = useState(false);
  const [principal, ...otras] = predicciones;
  const reducida = compacta && !ampliada;

  return (
    <section className={`tarjeta lateral ${reducida ? 'angosta' : ''}`}>
      <h2>Tu imagen</h2>
      {url && <img className={`foto ${reducida ? 'reducida' : ''}`} src={url} alt="Foto que subiste" />}
      {compacta && (
        <button className="boton enlace" aria-pressed={ampliada} onClick={() => setAmpliada(!ampliada)}>
          {ampliada ? 'Reducir imagen' : 'Ampliar imagen'}
        </button>
      )}
      {fase === 'chat' && principal && (
        <div className="resumen">
          <div className="fila grande">
            <strong>{principal.nombre}</strong>
            <strong className="azul">{porcentaje(principal.puntuacion)}</strong>
          </div>
          <div className="barra"><div style={{ width: `${principal.puntuacion}%` }} /></div>
          <p className="cautela">
            {principal.puntuacion <= UMBRAL && `Ninguna categoría supera el ${UMBRAL}%. `}
            Es una predicción del modelo, no un diagnóstico confirmado.
          </p>
          <h3>Otras categorías</h3>
          {otras.map((p) => (
            <div className="fila" key={p.nombre}><span>{p.nombre}</span><strong>{porcentaje(p.puntuacion)}</strong></div>
          ))}
        </div>
      )}
      {fase === 'imagen' && <button className="boton primario" onClick={onAnalizar}>Analizar imagen</button>}
      <button className="boton" onClick={onReiniciar} >
        {compacta ? 'Analizar otra imagen' : 'Eliminar imagen'}
      </button>
    </section>
  );
}
