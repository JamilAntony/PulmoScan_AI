"""Prueba de humo: carga ambos modelos y ejecuta la cascada con imágenes reales.

Uso (desde backend/):  python -m scripts.smoke_test [ruta_imagen ...]
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import inference  # noqa: E402


def main():
    inference.load_models()
    print("[OK] PEQML y ResNet-18 cargados")

    params = sum(p.numel() for p in inference._peqml.parameters() if p.requires_grad)
    print(f"[OK] PEQML parametros entrenables: {params}")

    for ruta in sys.argv[1:]:
        data = Path(ruta).read_bytes()
        r = inference.diagnosticar(data, Path(ruta).name)
        print(
            f"[OK] {Path(ruta).name}: {r['diagnostico']} "
            f"(conf={r['confianza']:.2%}, modelo={r['modelo_usado']}, "
            f"tiempos={r['tiempos']})"
        )


if __name__ == "__main__":
    main()
