"""PulmoScan AI — API pública de asistencia diagnóstica.

Sin autenticación, sin API keys, sin almacenamiento de datos de pacientes.
Licencia MIT — Universidad Peruana Unión.
"""
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from . import config, inference

MAX_UPLOAD_BYTES = 30 * 1024 * 1024  # 30 MB (los DICOM pueden ser grandes)

EXTENSIONES_VALIDAS = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".dcm", ".dicom")


@asynccontextmanager
async def lifespan(app: FastAPI):
    inference.load_models()
    yield


app = FastAPI(
    title=config.APP_NAME,
    version=config.APP_VERSION,
    description=config.APP_DESCRIPTION,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def raiz():
    return {
        "aplicacion": config.APP_NAME,
        "version": config.APP_VERSION,
        "descripcion": config.APP_DESCRIPTION,
        "licencia": "MIT",
        "autenticacion": "ninguna (acceso libre)",
        "endpoints": {
            "POST /diagnosticar": "Diagnóstico de radiografía de tórax (JPG, PNG, DICOM)",
            "GET /info": "Configuración técnica de los modelos",
            "GET /health": "Estado del servicio",
        },
        "advertencia": (
            "Herramienta de asistencia a la investigación. NO sustituye el "
            "diagnóstico de un profesional médico."
        ),
    }


@app.get("/health")
def health():
    return {"estado": "ok", "modelos_cargados": inference._peqml is not None}


@app.get("/info")
def info():
    return {
        "modelo_principal": {
            "nombre": "PEQML",
            "tipo": "Híbrido cuántico-clásico (HQCNN)",
            "parametros": 3360,
            "f1_macro_chest_xray": 0.896,
            "cuantico": config.QUANTUM_CONFIG,
        },
        "modelo_verificador": {
            "nombre": "ResNet-18",
            "tipo": "CNN clásica (transfer learning ImageNet)",
            "parametros": 11170000,
            "f1_macro_chest_xray": 0.956,
        },
        "cascada_decision": {
            "paso_1": "PEQML siempre se ejecuta primero",
            "paso_2": f"Si confianza PEQML >= {config.UMBRAL_PEQML:.0%} → resultado PEQML",
            "paso_3": f"Si confianza PEQML < {config.UMBRAL_PEQML:.0%} → se ejecuta ResNet-18",
            "paso_4": f"Si confianza ResNet-18 > {config.UMBRAL_RESNET:.0%} → resultado ResNet-18 con alerta",
            "paso_5": f"Si confianza ResNet-18 <= {config.UMBRAL_RESNET:.0%} → revisión humana requerida",
        },
        "preprocesamiento": {
            "tamano": list(config.IMG_SIZE),
            "escala_grises": "3 canales",
            "normalizacion": "ImageNet (mean/std)",
        },
        "clases": config.CLASS_NAMES,
        "dataset_entrenamiento": "Chest X-Ray Pneumonia (5,856 imágenes)",
        "privacidad": "Las imágenes se procesan en memoria y NO se almacenan.",
    }


@app.post("/diagnosticar")
async def diagnosticar(imagen: UploadFile = File(...)):
    nombre = imagen.filename or ""
    if nombre and not nombre.lower().endswith(EXTENSIONES_VALIDAS):
        raise HTTPException(
            status_code=415,
            detail=f"Formato no soportado. Use: {', '.join(EXTENSIONES_VALIDAS)}",
        )
    data = await imagen.read()
    if not data:
        raise HTTPException(status_code=400, detail="Archivo vacío")
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="Archivo demasiado grande (máx. 30 MB)")

    try:
        resultado = inference.diagnosticar(data, nombre)
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        raise HTTPException(
            status_code=422,
            detail="No se pudo procesar la imagen. Verifique que sea una radiografía válida (JPG, PNG o DICOM).",
        )

    resultado["archivo"] = nombre
    resultado["advertencia"] = (
        "Resultado generado por IA con fines de investigación. "
        "No sustituye el criterio de un profesional médico."
    )
    return resultado
