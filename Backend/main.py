from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware

import torch
import torch.nn as nn
from torchvision.models import convnext_small
from PIL import Image, UnidentifiedImageError
import io
import logging
import os
from pathlib import Path
from Backend.configuracion_modelo import configuracion_checkpoint, crear_transformacion
from Backend.chat import router as chat_router

logger = logging.getLogger(__name__)

BASE_DIR = Path(__file__).resolve().parent
RUTA_MODELO = Path(os.environ.get("DENTAL_MODEL_PATH", str(BASE_DIR / "oral_disease_model.pth"))).expanduser().resolve()
error_modelo = None

app = FastAPI()
app.include_router(chat_router)

# ==========================
# CORS
# ==========================

origins = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ==========================
# Clases del modelo
# ==========================

CLASES = {
    0: "Calculus",
    1: "Caries",
    2: "Gingivitis",
    3: "Hypodontia",
    4: "Tooth Discoloration",
    5: "Mouth Ulcer"
}

# ==========================
# Transformaciones
# ==========================

configuracion = configuracion_checkpoint({})
transformacion = crear_transformacion(configuracion)

# ==========================
# Arquitectura del modelo
# ==========================

class OralDiseaseModel(nn.Module):
    def __init__(self, num_classes=6):
        super().__init__()
        self.model = convnext_small(weights=None)
        in_features = self.model.classifier[-1].in_features
        self.model.classifier[-1] = nn.Linear(in_features, num_classes)

    def forward(self, x):
        return self.model(x)

# ==========================
# Cargar modelo
# ==========================

try:
    if not RUTA_MODELO.is_file():
        raise FileNotFoundError(f"No se encontraron los pesos entrenados en {RUTA_MODELO}")
    ckpt = torch.load(
        RUTA_MODELO,
        map_location="cpu",
        weights_only=True
    )

    configuracion = configuracion_checkpoint(ckpt)
    num_classes = 6
    CLASES = configuracion["clases"]
    transformacion = crear_transformacion(configuracion)

    modelo = OralDiseaseModel(num_classes=num_classes)
    modelo.load_state_dict(ckpt["model_state_dict"], strict=True)
    modelo.eval()

    print(f"Modelo cargado correctamente ({num_classes} clases)")

except Exception as e:
    error_modelo = str(e)
    print(f"Error cargando modelo: {e}")
    modelo = None


@app.get("/salud")
def salud():
    return {
        "estado": "listo" if modelo is not None else "clasificador_no_disponible",
        "clasificador_disponible": modelo is not None,
        "error_modelo": error_modelo,
        "categorias": list(CLASES.values()),
        "configuracion_modelo": configuracion,
    }

# ==========================
# Endpoint de predicción
# ==========================

@app.post("/predecir/")
async def predecir(file: UploadFile = File(...)):

    if modelo is None:
        raise HTTPException(
            status_code=503,
            detail="El clasificador no está disponible. Falta cargar sus pesos entrenados."
        )

    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="El archivo enviado no es una imagen."
        )

    try:

        contenido = await file.read()

        imagen = Image.open(
            io.BytesIO(contenido)
        ).convert("RGB")

        imagen_tensor = transformacion(imagen)
        imagen_batch = imagen_tensor.unsqueeze(0)

        with torch.no_grad():

            salida = modelo(imagen_batch)

            probabilidades = torch.softmax(
                salida,
                dim=1
            )

            clase_predicha = torch.argmax(
                probabilidades,
                dim=1
            ).item()

            confianza = probabilidades[
                0,
                clase_predicha
            ].item()

        probabilidades_por_clase = [{
            "nombre":CLASES[i],
            "probabilidad":round(probabilidades[0, i].item() * 100, 2)
        }
        for i in range(len(CLASES))
        ]

        return {
            "filename": file.filename,
            "diagnostico": CLASES[clase_predicha],
            "confianza": round(confianza * 100, 2),
            "probabilidades": probabilidades_por_clase
        }

    except (UnidentifiedImageError, Image.DecompressionBombError):
        raise HTTPException(
            status_code=400,
            detail="El archivo enviado no es una imagen válida."
        )
    except Exception:
        logger.exception("Error procesando la imagen")
        raise HTTPException(
            status_code=500,
            detail="Error interno procesando la imagen."
        )
