import type { ApiResponse } from '../types/types';
import { nombresCategorias } from '../types/types';

export default function ModalResultado({ data, setModal, entender }: {
    data: ApiResponse; setModal: (abierto: boolean) => void; entender: () => void;
}) {
    return <div className="fixed inset-0 z-40 flex items-center justify-center bg-black/50 p-4">
        <div role="dialog" aria-modal="true" aria-labelledby="resultado-titulo"
            className="max-h-[90dvh] w-full max-w-2xl overflow-y-auto rounded-3xl bg-white p-8 text-center text-black shadow-xl">
            <h2 id="resultado-titulo" className="text-3xl font-bold">Resultados</h2>
            <p className="mt-4">El modelo clasificó la imagen como <strong>{nombresCategorias[data.diagnostico] || data.diagnostico}</strong>,
                con una puntuación de <strong>{data.confianza}%</strong>.</p>
            <p className="my-4 rounded-lg bg-blue-50 p-3 text-sm">Es una predicción del modelo, no un diagnóstico confirmado. Un dentista debe evaluar tu caso.</p>
            <h3 className="mt-4 text-lg font-semibold">Puntuaciones de las otras categorías</h3>
            <ul className="my-4 space-y-1">{data.probabilidades.filter(p => p.nombre !== data.diagnostico).map(p =>
                <li key={p.nombre}>{nombresCategorias[p.nombre] || p.nombre}: {p.probabilidad}%</li>)}</ul>
            <div className="flex flex-wrap justify-center gap-3">
                <button type="button" onClick={entender} className="rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white">Entender el resultado</button>
                <button type="button" onClick={() => setModal(false)} className="rounded-lg border border-blue-400 px-5 py-3">Aceptar</button>
            </div>
        </div>
    </div>;
}
