import type { Prediccion } from '../types/types';
import { porcentaje, UMBRAL } from '../formato';

export default function Resultado({ predicciones, onEntender }: { predicciones: Prediccion[]; onEntender: () => void }) {
  const [principal, ...otras] = predicciones;
  const baja = principal.puntuacion <= UMBRAL;

  return (
    <section className="tarjeta principal" aria-live="polite">
      <div className="destacado">
        <div
          className="anillo"
          role="img"
          aria-label={`Puntuación del modelo: ${porcentaje(principal.puntuacion)}`}
          style={{ background: `conic-gradient(#1668c7 0 ${principal.puntuacion}%, #e8ecf2 0)` }}
        >
          <div><strong>{porcentaje(principal.puntuacion)}</strong><span>puntuación</span></div>
        </div>
        <div className="categoria">
          <span className="suave">El modelo clasificó la imagen como</span>
          <h2>{principal.nombre}</h2>
        </div>
      </div>
      <p className="cautela">
        {baja && <><strong>Interpreta con cautela:</strong> ninguna categoría supera el {UMBRAL}%. </>}
        Es una predicción del modelo, no un diagnóstico confirmado. Un dentista debe evaluar tu caso.
      </p>
      <button className="boton primario" onClick={onEntender}>Entender el resultado</button>
      <h3>Puntuaciones de las otras categorías</h3>
      {otras.map((p) => (
        <div key={p.nombre}>
          <div className="fila"><span>{p.nombre}</span><strong>{porcentaje(p.puntuacion)}</strong></div>
          <div className="barra fina"><div style={{ width: `${p.puntuacion}%` }} /></div>
        </div>
      ))}
    </section>
  );
}
