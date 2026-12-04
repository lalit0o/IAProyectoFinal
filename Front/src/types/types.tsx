export type ApiResponse = {
    filename: string;
    diagnostico: string;
    confianza: number;
    probabilidades: Probabilidades[]
}
type Probabilidades = {
    nombre: string;
    probabilidad: number;
}

export type ChatResponse = {
    respuesta: string;
    informacion_suficiente: boolean;
    categoria_modelo: string;
    fuentes: { fuente_id: string; titulo: string; institucion: string; url: string }[];
    evidencias: { fragmento_id: string; cita: string }[];
}

export const nombresCategorias: Record<string, string> = {
    Caries: 'Caries', Calculus: 'Sarro dental', Gingivitis: 'Gingivitis',
    Hypodontia: 'Hipodoncia', 'Mouth Ulcer': 'Úlcera bucal', Ulcers: 'Úlcera bucal',
    'Tooth Discoloration': 'Decoloración dental',
};

export type Fase = 'inicio' | 'imagen' | 'analizando' | 'resultado' | 'chat';
export type Prediccion = { categoria: string; nombre: string; puntuacion: number };
