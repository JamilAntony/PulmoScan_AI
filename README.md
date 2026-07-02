# PulmoScan AI

Aplicación web **open source (MIT)** de asistencia diagnóstica de **neumonía en
radiografías de tórax**, basada en el estudio empírico de modelos híbridos
cuántico-clásicos (HQCNN) de la Universidad Peruana Unión.

- **Sin autenticación** — acceso 100 % libre, sin API keys ni límites.
- **Sin almacenamiento de datos** — las imágenes se procesan en memoria y se descartan.
- **Modelo principal: PEQML** — híbrido cuántico-clásico de solo **3,360 parámetros**, en su **configuración óptima de 6 qubits**.
- **Verificador: ResNet-18** — se ejecuta solo cuando PEQML tiene confianza < 70 %.
- **Informe en PDF** — exportación del diagnóstico generada en el navegador (sin envío a terceros).

## Arquitectura

```
┌─────────────┐   /api/*   ┌──────────────────┐
│  Frontend    │ ─────────► │  Backend FastAPI  │
│  nginx :3000 │   proxy    │  uvicorn :8000    │
└─────────────┘            │  PyTorch+PennyLane│
                           └──────────────────┘
```

### Cascada de decisión (según la investigación)

1. **PEQML** se ejecuta siempre primero (~ms, circuito de 6 qubits simulado).
2. Confianza PEQML **≥ 70 %** → se muestra el resultado de PEQML.
3. Confianza PEQML **< 70 %** → se ejecuta **ResNet-18** como verificador.
4. Confianza ResNet-18 **> 80 %** → resultado ResNet-18 **con alerta**.
5. Confianza ResNet-18 **≤ 80 %** → **"Revisión humana requerida"**.

### Circuito cuántico desplegado (checkpoint `peqml_chest_6q.pt`)

| Parámetro | Valor |
|---|---|
| Qubits | **6** (óptimo del ablativo) |
| Profundidad | 2 capas (BasicEntanglerLayers) |
| Entrelazamiento | Circular (anillo CNOT) |
| Codificación | Angle_RY |
| Simulador | PennyLane `lightning.qubit` (CPU) |
| Parámetros entrenables | 3,360 |

> **Configuración óptima del estudio.** El análisis ablativo identificó 6 qubits
> (F1=0.916), 2 capas (0.919), entrelazamiento circular (0.921) y codificación
> Angle_RY (0.931) como la mejor combinación. Este modelo fue **entrenado con esa
> configuración** sobre el dataset Chest X-Ray, obteniendo **F1-macro=0.896 y
> Accuracy=0.915 en test** (F1 de validación 0.913, en línea con el ablativo).
> El script de entrenamiento reproducible está en
> [`backend/scripts/train_peqml_6q.py`](backend/scripts/train_peqml_6q.py).

## Ejecución con Docker (recomendado)

```bash
docker compose up --build
```

- Frontend: **http://localhost:3000**
- API: **http://localhost:8000** (documentación interactiva en `/docs`)

> El backend usa PyTorch **CPU** para que la imagen sea ligera y portátil.
> `lightning.gpu` requiere CUDA + NVIDIA Container Toolkit; para un circuito
> de 4 qubits la simulación CPU es más rápida que el overhead de GPU.

## Ejecución local sin Docker

```bash
cd backend
python -m venv .venv && .venv\Scripts\activate    # Windows
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
uvicorn app.main:app --reload

# En otra terminal (requiere Node.js 20+):
cd frontend
npm install
npm run dev        # http://localhost:5173 con proxy /api al backend
```

## API

| Método | Ruta | Descripción |
|---|---|---|
| `GET` | `/` | Información general de la API |
| `POST` | `/diagnosticar` | Diagnóstico de imagen (`multipart/form-data`, campo `imagen`) |
| `GET` | `/info` | Configuración técnica de modelos y cascada |
| `GET` | `/health` | Estado del servicio |

### Ejemplo

```bash
curl -X POST http://localhost:8000/diagnosticar \
  -F "imagen=@radiografia.jpg"
```

```json
{
  "diagnostico": "PNEUMONIA",
  "confianza": 0.9134,
  "nivel_confianza": "alto",
  "modelo_usado": "PEQML (híbrido cuántico-clásico)",
  "verificado_por_resnet": false,
  "probabilidades": { "NORMAL": 0.0866, "PNEUMONIA": 0.9134 },
  "tiempos": { "peqml_ms": 21.4, "resnet_ms": null, "total_ms": 25.1 }
}
```

Formatos soportados: **JPG, PNG, BMP, WEBP y DICOM (.dcm)**.

## Estructura del proyecto

```
PulmoScan_AI/
├── docker-compose.yml
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   ├── app/
│   │   ├── main.py        # Endpoints FastAPI
│   │   ├── models.py      # PEQML + ResNet-18 (réplica del notebook)
│   │   ├── inference.py   # Preprocesamiento + cascada de decisión
│   │   └── config.py      # Umbrales y configuración cuántica
│   ├── weights/           # Checkpoints entrenados (chest X-ray)
│   └── scripts/smoke_test.py
└── frontend/
    ├── Dockerfile         # build React (Vite) + nginx con proxy /api
    ├── nginx.conf
    ├── package.json
    ├── vite.config.js
    └── src/               # Aplicación React (componentes)
```

## ⚠️ Advertencia médica

PulmoScan AI es una herramienta de **investigación y asistencia**. Sus
resultados **no sustituyen** el diagnóstico de un profesional médico
calificado.

## Créditos

Basado en el proyecto de investigación *"Modelos híbridos cuántico-clásicos
(HQCNN) para clasificación de imágenes pulmonares"* — Universidad Peruana
Unión. Datasets: Chest X-Ray Pneumonia (Kermany et al.) e IQ-OTH/NCCD.
Stack: FastAPI · PyTorch · PennyLane · React (Vite) · nginx · Docker.
