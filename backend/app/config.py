"""Configuración central de PulmoScan AI.

Los valores del circuito cuántico corresponden EXACTAMENTE al checkpoint
entrenado en la investigación (objetivo4_gpu_v2.ipynb, checkpoints_gpu_v2/chest).
"""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
WEIGHTS_DIR = BASE_DIR / "weights"

PEQML_WEIGHTS = WEIGHTS_DIR / "peqml_chest_6q.pt"
RESNET_WEIGHTS = WEIGHTS_DIR / "resnet18_chest.pt"

# Preprocesamiento idéntico al pipeline de evaluación del estudio (tfm_ev)
IMG_SIZE = (128, 128)
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]

# Orden de clases según ImageFolder (alfabético) del dataset Chest X-Ray
CLASS_NAMES = ["NORMAL", "PNEUMONIA"]

# Configuración cuántica del checkpoint PEQML desplegado.
# Corresponde a la configuración ÓPTIMA identificada en el análisis ablativo
# del estudio: 6 qubits / 2 capas / entrelazamiento circular / Angle_RY.
QUANTUM_CONFIG = {
    "modelo": "PEQML",
    "n_qubits": 6,
    "profundidad_capas": 2,
    "entrelazamiento": "circular (BasicEntanglerLayers, anillo CNOT)",
    "codificacion": "Angle_RY (AngleEmbedding rotation='Y')",
    "simulador": "PennyLane lightning.qubit (CPU)",
    "parametros_entrenables": 3360,
    "nota_investigacion": (
        "Configuración óptima según el análisis ablativo del estudio: "
        "6 qubits (F1-macro=0.916), 2 capas (0.919), entrelazamiento circular "
        "(0.921) y codificación Angle_RY (0.931). Este modelo fue entrenado "
        "con dicha configuración sobre el dataset Chest X-Ray."
    ),
}

# Umbrales de la cascada de decisión (según diseño de la investigación)
UMBRAL_PEQML = 0.70    # confianza mínima para aceptar PEQML directamente
UMBRAL_RESNET = 0.80   # confianza mínima para aceptar ResNet-18 como verificador

APP_NAME = "PulmoScan AI"
APP_VERSION = "1.0.0"
APP_DESCRIPTION = (
    "Asistente de diagnóstico de neumonía en radiografías de tórax mediante "
    "modelos híbridos cuántico-clásicos (HQCNN). Open source, sin autenticación "
    "y sin almacenamiento de datos de pacientes. Universidad Peruana Unión."
)
