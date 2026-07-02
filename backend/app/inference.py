"""Preprocesamiento de imágenes y cascada de decisión PEQML → ResNet-18."""
import io
import time

import numpy as np
import torch
import torchvision.transforms as T
from PIL import Image

from . import config, models

# Idéntico a tfm_ev del estudio: Resize -> Grayscale(3) -> ToTensor -> Normalize
_transform = T.Compose([
    T.Resize(config.IMG_SIZE),
    T.Grayscale(num_output_channels=3),
    T.ToTensor(),
    T.Normalize(config.MEAN, config.STD),
])

_peqml: torch.nn.Module | None = None
_resnet: torch.nn.Module | None = None


def load_models() -> None:
    global _peqml, _resnet
    _peqml = models.build_peqml(nc=len(config.CLASS_NAMES))
    _resnet = models.build_resnet18(nc=len(config.CLASS_NAMES))


def _dicom_to_pil(data: bytes) -> Image.Image:
    import pydicom
    from pydicom.pixels import apply_voi_lut

    ds = pydicom.dcmread(io.BytesIO(data))
    arr = ds.pixel_array.astype(np.float32)
    try:
        arr = apply_voi_lut(ds.pixel_array, ds).astype(np.float32)
    except Exception:
        pass
    if getattr(ds, "PhotometricInterpretation", "") == "MONOCHROME1":
        arr = arr.max() - arr
    arr -= arr.min()
    if arr.max() > 0:
        arr = arr / arr.max()
    arr = (arr * 255.0).astype(np.uint8)
    if arr.ndim == 3:  # multiframe o RGB: tomar primer frame / convertir
        arr = arr[0] if arr.shape[0] not in (3, 4) else np.moveaxis(arr, 0, -1)
    return Image.fromarray(arr).convert("L")


def bytes_to_tensor(data: bytes, filename: str = "") -> torch.Tensor:
    name = filename.lower()
    if name.endswith((".dcm", ".dicom")) or data[128:132] == b"DICM":
        img = _dicom_to_pil(data)
    else:
        img = Image.open(io.BytesIO(data))
        img.load()
    return _transform(img).unsqueeze(0)


@torch.no_grad()
def _predict(model: torch.nn.Module, tensor: torch.Tensor):
    t0 = time.perf_counter()
    logits = model(tensor)
    elapsed_ms = (time.perf_counter() - t0) * 1000
    probs = torch.softmax(logits.float(), dim=1)[0]
    idx = int(probs.argmax())
    return idx, float(probs[idx]), {c: round(float(p), 4) for c, p in zip(config.CLASS_NAMES, probs)}, elapsed_ms


def _nivel(conf: float) -> str:
    if conf > 0.70:
        return "alto"
    if conf >= 0.50:
        return "medio"
    return "bajo"


def diagnosticar(data: bytes, filename: str = "") -> dict:
    """Cascada de decisión de la investigación:

    1. Siempre ejecutar PEQML primero.
    2. Confianza PEQML >= 70%  -> resultado PEQML.
    3. Confianza PEQML < 70%   -> ejecutar ResNet-18 como verificador.
    4. Confianza ResNet > 80%  -> resultado ResNet-18 con alerta.
    5. Confianza ResNet <= 80% -> revisión humana requerida.
    """
    if _peqml is None or _resnet is None:
        raise RuntimeError("Modelos no cargados")

    t_total = time.perf_counter()
    tensor = bytes_to_tensor(data, filename)

    idx_q, conf_q, probs_q, ms_q = _predict(_peqml, tensor)
    tiempos = {"peqml_ms": round(ms_q, 2), "resnet_ms": None}

    if conf_q >= config.UMBRAL_PEQML:
        resultado = {
            "diagnostico": config.CLASS_NAMES[idx_q],
            "confianza": round(conf_q, 4),
            "modelo_usado": "PEQML (híbrido cuántico-clásico)",
            "verificado_por_resnet": False,
            "revision_humana_requerida": False,
            "alerta": None,
            "probabilidades": probs_q,
        }
    else:
        idx_r, conf_r, probs_r, ms_r = _predict(_resnet, tensor)
        tiempos["resnet_ms"] = round(ms_r, 2)
        if conf_r > config.UMBRAL_RESNET:
            resultado = {
                "diagnostico": config.CLASS_NAMES[idx_r],
                "confianza": round(conf_r, 4),
                "modelo_usado": "ResNet-18 (verificador clásico)",
                "verificado_por_resnet": True,
                "revision_humana_requerida": False,
                "alerta": (
                    "El modelo cuántico PEQML tuvo confianza baja "
                    f"({conf_q:.1%}); el resultado proviene del verificador ResNet-18."
                ),
                "probabilidades": probs_r,
            }
        else:
            resultado = {
                "diagnostico": "REVISION_HUMANA",
                "confianza": round(max(conf_q, conf_r), 4),
                "modelo_usado": None,
                "verificado_por_resnet": True,
                "revision_humana_requerida": True,
                "alerta": (
                    "Ningún modelo alcanzó el umbral de confianza "
                    f"(PEQML={conf_q:.1%}, ResNet-18={conf_r:.1%}). "
                    "Se requiere evaluación por un especialista."
                ),
                "probabilidades": {
                    "PEQML": probs_q,
                    "ResNet-18": probs_r,
                },
            }

    tiempos["total_ms"] = round((time.perf_counter() - t_total) * 1000, 2)
    resultado["nivel_confianza"] = _nivel(resultado["confianza"])
    resultado["tiempos"] = tiempos
    resultado["configuracion_cuantica"] = {
        "n_qubits": config.QUANTUM_CONFIG["n_qubits"],
        "profundidad_capas": config.QUANTUM_CONFIG["profundidad_capas"],
        "entrelazamiento": config.QUANTUM_CONFIG["entrelazamiento"],
        "codificacion": config.QUANTUM_CONFIG["codificacion"],
    }
    return resultado
