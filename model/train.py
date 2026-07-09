"""WiFall Watch — train the CNN-LSTM fall detection model (#20).

Run from the repo root (matches model/train.Dockerfile's CMD, which runs
this same file as `python train.py` from /workspace after `COPY model/ .`):

    python model/train.py --epochs 30

Expects model/preprocessing/pipeline.py (#19) to have already produced
data/processed/UT_HAR/{X,y}_{train,val,test}.npy.

Checkpoints every epoch to --checkpoint-dir so an interrupted GPU session
is cheap to resume (see infra/README.md's GPU credit discipline).
"""
import argparse
import time
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
from sklearn.metrics import classification_report
from torch.utils.data import DataLoader, TensorDataset

from architecture import CNNLSTM
from preprocessing.labels import UT_HAR_LABELS


def load_split(data_dir: Path, split: str) -> tuple[torch.Tensor, torch.Tensor]:
    x = np.load(data_dir / f"X_{split}.npy")
    y = np.load(data_dir / f"y_{split}.npy")
    return torch.from_numpy(x).float(), torch.from_numpy(y).long()


def predict_all(model: nn.Module, loader: DataLoader, device: torch.device) -> tuple[list, list]:
    model.eval()
    y_true, y_pred = [], []
    with torch.no_grad():
        for x, y in loader:
            x = x.to(device)
            preds = model(x).argmax(dim=1).cpu()
            y_true.extend(y.tolist())
            y_pred.extend(preds.tolist())
    return y_true, y_pred


def evaluate(model: nn.Module, loader: DataLoader, device: torch.device) -> float:
    model.eval()
    correct, total = 0, 0
    with torch.no_grad():
        for x, y in loader:
            x, y = x.to(device), y.to(device)
            preds = model(x).argmax(dim=1)
            correct += (preds == y).sum().item()
            total += y.size(0)
    return correct / total


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/processed/UT_HAR")
    parser.add_argument("--checkpoint-dir", default="model/checkpoints")
    parser.add_argument("--epochs", type=int, default=30)
    parser.add_argument("--batch-size", type=int, default=64)
    parser.add_argument("--lr", type=float, default=1e-3)
    args = parser.parse_args()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[device] {device} (torch {torch.__version__})")

    data_dir = Path(args.data_dir)
    x_train, y_train = load_split(data_dir, "train")
    x_val, y_val = load_split(data_dir, "val")
    print(f"[data] train={tuple(x_train.shape)} val={tuple(x_val.shape)}")

    train_loader = DataLoader(
        TensorDataset(x_train, y_train), batch_size=args.batch_size, shuffle=True
    )
    val_loader = DataLoader(TensorDataset(x_val, y_val), batch_size=args.batch_size)

    num_classes = len(UT_HAR_LABELS)
    in_channels = x_train.shape[-1]
    model = CNNLSTM(in_channels=in_channels, num_classes=num_classes).to(device)
    optimizer = torch.optim.Adam(model.parameters(), lr=args.lr)
    criterion = nn.CrossEntropyLoss()

    checkpoint_dir = Path(args.checkpoint_dir)
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    best_val_acc = 0.0
    for epoch in range(1, args.epochs + 1):
        model.train()
        start = time.time()
        running_loss = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            loss = criterion(model(x), y)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * x.size(0)

        train_loss = running_loss / len(train_loader.dataset)
        val_acc = evaluate(model, val_loader, device)
        best_val_acc = max(best_val_acc, val_acc)
        elapsed = time.time() - start
        print(
            f"[epoch {epoch}/{args.epochs}] loss={train_loss:.4f} "
            f"val_acc={val_acc:.4f} ({elapsed:.1f}s)"
        )

        torch.save(
            {
                "epoch": epoch,
                "model_state_dict": model.state_dict(),
                "optimizer_state_dict": optimizer.state_dict(),
                "val_acc": val_acc,
                "labels": UT_HAR_LABELS,
            },
            checkpoint_dir / f"epoch_{epoch}.pt",
        )

    print(f"[done] best val_acc={best_val_acc:.4f}")

    x_test, y_test = load_split(data_dir, "test")
    test_loader = DataLoader(TensorDataset(x_test, y_test), batch_size=args.batch_size)
    test_acc = evaluate(model, test_loader, device)
    print(f"[test] held-out accuracy={test_acc:.4f}")

    y_true, y_pred = predict_all(model, test_loader, device)
    print(
        classification_report(
            y_true, y_pred, labels=list(range(num_classes)), target_names=UT_HAR_LABELS
        )
    )


if __name__ == "__main__":
    main()
