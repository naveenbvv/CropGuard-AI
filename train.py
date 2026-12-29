"""Transfer Learning CNN training pipeline with real-world lighting/background augmentations."""

from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from config import (
    BASE_DIR,
    BATCH_SIZE,
    CLASS_NAMES_PATH,
    EPOCHS,
    IMAGE_SIZE,
    LEARNING_RATE,
    MODEL_ARCH,
    MODEL_PATH,
    MODELS_DIR,
    PLOTS_DIR,
    RANDOM_SEED,
    SPLIT_DATA_DIR,
)

os.environ.setdefault("MPLCONFIGDIR", str(BASE_DIR / ".mplconfig"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, WeightedRandomSampler
from torchvision import datasets, transforms
from torchvision.transforms import v2 as transforms_v2

from src.dataset import download_plantvillage_color, prepare_splits
from src.model import build_model, save_checkpoint


def set_seed(seed: int) -> None:
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def build_dataloaders(split_dir: Path, batch_size: int):
    """
    Create DataLoaders with domain-balanced sampling so real-world PlantDoc photos
    receive higher sampling weight alongside PlantVillage images.
    """
    base_transform = transforms.Compose([
        transforms.Resize(IMAGE_SIZE),
        transforms.ToTensor(),
    ])

    train_dataset = datasets.ImageFolder(split_dir / "train", transform=base_transform)
    val_dataset = datasets.ImageFolder(split_dir / "val", transform=base_transform)

    # Give real-world PlantDoc images (`pd_` prefix) an 8x sampling boost so the model
    # learns real-world backgrounds & camera conditions without losing PlantVillage precision.
    sample_weights = [
        8.0 if Path(path).name.startswith("pd_") else 1.0
        for path, _ in train_dataset.samples
    ]
    sampler = WeightedRandomSampler(
        weights=sample_weights,
        num_samples=len(train_dataset),
        replacement=True,
    )

    pin_memory = torch.cuda.is_available()
    train_loader = DataLoader(
        train_dataset,
        batch_size=batch_size,
        sampler=sampler,
        num_workers=0,
        pin_memory=pin_memory,
    )
    val_loader = DataLoader(
        val_dataset,
        batch_size=batch_size,
        shuffle=False,
        num_workers=0,
        pin_memory=pin_memory,
    )
    return train_loader, val_loader, train_dataset.classes


def build_gpu_augmentation() -> nn.Module:
    """Real-world lighting, color, perspective, and spatial GPU augmentations."""
    return transforms_v2.Compose([
        transforms_v2.RandomResizedCrop(IMAGE_SIZE, scale=(0.65, 1.0), ratio=(0.8, 1.25), antialias=True),
        transforms_v2.RandomHorizontalFlip(p=0.5),
        transforms_v2.RandomVerticalFlip(p=0.3),
        transforms_v2.RandomAffine(degrees=30, translate=(0.12, 0.12), scale=(0.85, 1.15)),
        transforms_v2.ColorJitter(brightness=0.3, contrast=0.3, saturation=0.25, hue=0.04),
    ])


def save_training_curves(history: dict, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    epochs_range = range(1, len(history["train_loss"]) + 1)

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(epochs_range, history["train_acc"], marker="o", label="Train Accuracy")
    axes[0].plot(epochs_range, history["val_acc"], marker="s", label="Validation Accuracy")
    axes[0].set_title("EfficientNet-B0 Training & Validation Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend()

    axes[1].plot(epochs_range, history["train_loss"], marker="o", label="Train Loss")
    axes[1].plot(epochs_range, history["val_loss"], marker="s", label="Validation Loss")
    axes[1].set_title("EfficientNet-B0 Training & Validation Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Cross-Entropy Loss")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend()

    plt.tight_layout()
    plt.savefig(output_path, dpi=150)
    plt.close(fig)


def train_model(
    epochs: int = EPOCHS,
    batch_size: int = BATCH_SIZE,
    lr: float = LEARNING_RATE,
    arch: str = MODEL_ARCH,
    skip_download: bool = False,
) -> None:
    set_seed(RANDOM_SEED)

    if not skip_download:
        download_plantvillage_color()
    prepare_splits()

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"[Train] Arch: {arch} | Device: {device}" + (f" ({torch.cuda.get_device_name(0)})" if device.type == "cuda" else ""))

    train_loader, val_loader, class_names = build_dataloaders(SPLIT_DATA_DIR, batch_size=batch_size)
    num_classes = len(class_names)
    print(f"[Train] Classes: {num_classes} | Train batches: {len(train_loader)} | Val batches: {len(val_loader)}")

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    CLASS_NAMES_PATH.write_text(json.dumps(class_names, indent=2), encoding="utf-8")

    model = build_model(arch=arch, num_classes=num_classes, pretrained=True).to(device)
    gpu_aug = build_gpu_augmentation().to(device)
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-6)
    scaler = torch.amp.GradScaler("cuda", enabled=(device.type == "cuda"))

    history = {"train_loss": [], "train_acc": [], "val_loss": [], "val_acc": []}
    best_val_acc = 0.0

    for epoch in range(1, epochs + 1):
        t0 = time.time()
        model.train()
        running_loss = 0.0
        running_correct = 0
        total_train = 0

        for step, (images, labels) in enumerate(train_loader, start=1):
            images = images.to(device, non_blocking=True)
            labels = labels.to(device, non_blocking=True)
            images = gpu_aug(images)

            optimizer.zero_grad(set_to_none=True)
            with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                logits = model(images)
                loss = criterion(logits, labels)

            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()

            running_loss += loss.item() * images.size(0)
            preds = logits.argmax(dim=1)
            running_correct += (preds == labels).sum().item()
            total_train += images.size(0)

            if step % 300 == 0 or step == len(train_loader):
                print(
                    f"  Epoch {epoch:02d} [{step:04d}/{len(train_loader):04d}] "
                    f"Loss: {running_loss / total_train:.4f} Acc: {running_correct / total_train:.4f}",
                    flush=True,
                )

        scheduler.step()
        train_loss = running_loss / total_train
        train_acc = running_correct / total_train

        model.eval()
        val_loss_sum = 0.0
        val_correct = 0
        total_val = 0
        with torch.no_grad():
            for images, labels in val_loader:
                images = images.to(device, non_blocking=True)
                labels = labels.to(device, non_blocking=True)
                with torch.amp.autocast("cuda", enabled=(device.type == "cuda")):
                    logits = model(images)
                    loss = criterion(logits, labels)
                val_loss_sum += loss.item() * images.size(0)
                preds = logits.argmax(dim=1)
                val_correct += (preds == labels).sum().item()
                total_val += images.size(0)

        val_loss = val_loss_sum / total_val
        val_acc = val_correct / total_val

        history["train_loss"].append(round(train_loss, 4))
        history["train_acc"].append(round(train_acc, 4))
        history["val_loss"].append(round(val_loss, 4))
        history["val_acc"].append(round(val_acc, 4))

        elapsed = time.time() - t0
        print(
            f"Epoch {epoch:02d}/{epochs:02d} ({elapsed:.1f}s) | "
            f"Train Loss: {train_loss:.4f} Acc: {train_acc:.4f} | "
            f"Val Loss: {val_loss:.4f} Acc: {val_acc:.4f}",
            flush=True,
        )

        if val_acc >= best_val_acc:
            best_val_acc = val_acc
            save_checkpoint(
                model=model,
                class_names=class_names,
                image_size=IMAGE_SIZE,
                path=str(MODEL_PATH),
                arch=arch,
                extra_metadata={
                    "best_val_acc": round(best_val_acc, 4),
                    "epochs_trained": epoch,
                    "history": history,
                },
            )
            print(f"  -> Saved improved checkpoint (val_acc={best_val_acc:.4f})", flush=True)

    save_training_curves(history, PLOTS_DIR / "training_curves.png")
    print(f"[Train] Finished. Best validation accuracy: {best_val_acc:.4f}. Saved model to {MODEL_PATH}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Train Transfer Learning CNN on PlantVillage + PlantDoc.")
    parser.add_argument("--epochs", type=int, default=EPOCHS)
    parser.add_argument("--batch-size", type=int, default=BATCH_SIZE)
    parser.add_argument("--lr", type=float, default=LEARNING_RATE)
    parser.add_argument("--arch", type=str, default=MODEL_ARCH)
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    train_model(
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        arch=args.arch,
        skip_download=args.skip_download,
    )
