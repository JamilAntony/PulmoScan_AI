"""Entrena la variante PEQML de 6 qubits (configuración óptima del estudio).

Replica fielmente el protocolo del notebook objetivo4_gpu_v2.ipynb:
  - Preprocesamiento tfm_tr / tfm_ev (128x128, grayscale 3ch, aug + Normalize ImageNet)
  - WeightedRandomSampler + CrossEntropyLoss con class weights
  - Adam(lr=1e-3), MultiStepLR(milestones=[10], gamma=0.1)
  - Early stopping sobre F1-macro de validación
  - Arquitectura PEQML idéntica salvo n_qubits = 6 (config óptima):
    Angle_RY encoding + BasicEntanglerLayers de 2 capas (entrelazamiento circular)

Uso (desde backend/):  python -m scripts.train_peqml_6q
Genera:                weights/peqml_chest_6q.pt
"""
import time
from pathlib import Path

import numpy as np
import pennylane as qml
import torch
import torch.nn as nn
import torchvision.transforms as T
from pennylane.qnn import TorchLayer
from sklearn.metrics import accuracy_score, f1_score
from torch.utils.data import DataLoader, WeightedRandomSampler
from torchvision.datasets import ImageFolder

SEED = 42
torch.manual_seed(SEED)
np.random.seed(SEED)

BASE = Path(__file__).resolve().parent.parent
CHEST = BASE.parent.parent.parent / "etl_output" / "chest_xray"
OUT = BASE / "weights" / "peqml_chest_6q.pt"

N_QUBITS = 6
N_LAYERS = 2
DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")

IMG_SIZE = (128, 128)
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]

tfm_tr = T.Compose([
    T.Resize(IMG_SIZE),
    T.Grayscale(num_output_channels=3),
    T.RandomRotation(10),
    T.RandomHorizontalFlip(),
    T.ColorJitter(brightness=0.15),
    T.RandomAffine(degrees=0, scale=(0.90, 1.10)),
    T.ToTensor(),
    T.Normalize(MEAN, STD),
])
tfm_ev = T.Compose([
    T.Resize(IMG_SIZE),
    T.Grayscale(num_output_channels=3),
    T.ToTensor(),
    T.Normalize(MEAN, STD),
])


def get_qdev(n):
    try:
        return qml.device("lightning.qubit", wires=n)
    except Exception:
        return qml.device("default.qubit", wires=n)


_dev = get_qdev(N_QUBITS)


@qml.qnode(_dev, interface="torch", diff_method="adjoint")
def circuit_peqml(inputs, weights):
    qml.AngleEmbedding(inputs, wires=range(N_QUBITS), rotation="Y")
    qml.BasicEntanglerLayers(weights, wires=range(N_QUBITS))
    return [qml.expval(qml.PauliZ(i)) for i in range(N_QUBITS)]


class PEQML(nn.Module):
    def __init__(self, nc):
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
        dv = x.device
        x = self.feat(x).flatten(1)
        qi = self.pre_q(x).float().cpu() * torch.pi
        return self.cls(self.ql(qi).to(dv).to(x.dtype))


def make_loaders(root, bs=16):
    root = Path(root)
    ds_tr = ImageFolder(root / "train", transform=tfm_tr)
    ds_va = ImageFolder(root / "val", transform=tfm_ev)
    ds_te = ImageFolder(root / "test", transform=tfm_ev)
    tgts = torch.tensor(ds_tr.targets)
    sw = (1.0 / torch.bincount(tgts).float())[tgts]
    ltr = DataLoader(ds_tr, batch_size=bs, sampler=WeightedRandomSampler(sw, len(sw), True), num_workers=0)
    lva = DataLoader(ds_va, batch_size=bs, shuffle=False, num_workers=0)
    lte = DataLoader(ds_te, batch_size=bs, shuffle=False, num_workers=0)
    return ltr, lva, lte, ds_tr.class_to_idx


def class_weights(root):
    ds = ImageFolder(Path(root) / "train")
    tgts = torch.tensor(ds.targets)
    cw = 1.0 / torch.bincount(tgts).float()
    return (cw / cw.sum()).to(DEVICE)


@torch.no_grad()
def evaluate(model, loader):
    model.eval()
    preds, labs = [], []
    for imgs, lbls in loader:
        logits = model(imgs.to(DEVICE))
        preds.extend(logits.argmax(1).cpu().numpy())
        labs.extend(lbls.numpy())
    return accuracy_score(labs, preds), f1_score(labs, preds, average="macro", zero_division=0)


def main(max_ep=50, patience=5):
    print(f"Device: {DEVICE} | dataset: {CHEST}")
    tr, va, te, cls_to_idx = make_loaders(CHEST, bs=16)
    print(f"Clases: {cls_to_idx}")
    cw = class_weights(CHEST)

    model = PEQML(nc=2).to(DEVICE)
    params = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f"Parametros entrenables: {params} | qubits={N_QUBITS} capas={N_LAYERS}")

    crit = nn.CrossEntropyLoss(weight=cw)
    opt = torch.optim.Adam(model.parameters(), lr=1e-3)
    sch = torch.optim.lr_scheduler.MultiStepLR(opt, milestones=[10], gamma=0.1)

    best_f1, no_imp = 0.0, 0
    for ep in range(1, max_ep + 1):
        model.train()
        t0 = time.time()
        tloss = 0.0
        for imgs, lbls in tr:
            imgs, lbls = imgs.to(DEVICE), lbls.to(DEVICE)
            opt.zero_grad(set_to_none=True)
            loss = crit(model(imgs).float(), lbls)
            loss.backward()
            opt.step()
            tloss += loss.item() * imgs.size(0)
        sch.step()
        acc, f1 = evaluate(model, va)
        print(
            f"Ep {ep:3d} | {time.time() - t0:6.1f}s | tr_loss={tloss / len(tr.dataset):.4f} "
            f"| val_acc={acc:.4f} | val_F1={f1:.4f}",
            flush=True,
        )
        if f1 > best_f1:
            best_f1, no_imp = f1, 0
            torch.save(model.state_dict(), OUT)
            print(f"    * checkpoint guardado (F1={f1:.4f}) -> {OUT.name}", flush=True)
        else:
            no_imp += 1
            if no_imp >= patience:
                print(f"Early stopping en epoca {ep}", flush=True)
                break

    model.load_state_dict(torch.load(OUT, map_location=DEVICE))
    acc, f1 = evaluate(model, te)
    print(f"\n=== TEST | Accuracy={acc:.4f}  F1-macro={f1:.4f} ===", flush=True)
    print(f"Mejor F1 validacion: {best_f1:.4f}", flush=True)


if __name__ == "__main__":
    main()
