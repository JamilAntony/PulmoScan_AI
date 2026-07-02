"""Arquitecturas de los modelos, replicadas 1:1 desde el notebook de
entrenamiento (objetivo4_gpu_v2.ipynb) para que los state_dict de
checkpoints_gpu_v2/chest carguen sin remapeo de claves.
"""
import pennylane as qml
import torch
import torch.nn as nn
from pennylane.qnn import TorchLayer
from torchvision.models import resnet18

from . import config

N_QUBITS = config.N_QUBITS
N_LAYERS = config.N_LAYERS


def _get_qdev(n: int):
    try:
        return qml.device("lightning.qubit", wires=n)
    except Exception:
        return qml.device("default.qubit", wires=n)


_dev_peqml = _get_qdev(N_QUBITS)


@qml.qnode(_dev_peqml, interface="torch")
def circuit_peqml(inputs, weights):
    qml.AngleEmbedding(inputs, wires=range(N_QUBITS), rotation="Y")
    qml.BasicEntanglerLayers(weights, wires=range(N_QUBITS))
    return [qml.expval(qml.PauliZ(i)) for i in range(N_QUBITS)]


class PEQML(nn.Module):
    """Parameter-Efficient Quantum Machine Learning (Abdur & Kim, 2025).

    CNN depthwise-separable ligera + circuito de 6 qubits con codificación
    Angle_RY y 2 capas BasicEntangler (entrelazamiento circular). Esta es la
    configuración óptima identificada en el análisis ablativo del estudio.
    """

    def __init__(self, nc: int):
        super().__init__()

        def dw(ic, oc, s=1):
            return nn.Sequential(
                nn.Conv2d(ic, ic, 3, stride=s, padding=1, groups=ic, bias=False),
                nn.Conv2d(ic, oc, 1, bias=False),
                nn.BatchNorm2d(oc),
                nn.ReLU6(),
            )

        self.feat = nn.Sequential(
            nn.Conv2d(3, 8, 3, stride=2, padding=1, bias=False),
            nn.BatchNorm2d(8),
            nn.ReLU6(),
            dw(8, 16, 2),
            dw(16, 32, 2),
            dw(32, 32, 2),
            nn.AdaptiveAvgPool2d((2, 2)),
        )
        self.pre_q = nn.Sequential(nn.Linear(128, N_QUBITS), nn.Tanh())
        self.ql = TorchLayer(circuit_peqml, {"weights": (N_LAYERS, N_QUBITS)})
        self.cls = nn.Linear(N_QUBITS, nc)

    def forward(self, x):
        x = self.feat(x).flatten(1)
        qi = self.pre_q(x).float() * torch.pi
        return self.cls(self.ql(qi).to(x.dtype))


def build_peqml(nc: int = 2) -> PEQML:
    model = PEQML(nc)
    state = torch.load(config.PEQML_WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict(state)
    model.eval()
    return model


def build_resnet18(nc: int = 2) -> nn.Module:
    model = resnet18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, nc)
    state = torch.load(config.RESNET_WEIGHTS, map_location="cpu", weights_only=True)
    model.load_state_dict(state)
    model.eval()
    return model
