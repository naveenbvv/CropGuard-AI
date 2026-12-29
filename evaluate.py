"""Evaluate trained model on unseen test set (PlantVillage + PlantDoc real captures)."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Dict, List

from config import BASE_DIR, BATCH_SIZE, IMAGE_SIZE, METRICS_PATH, MODEL_PATH, PLOTS_DIR, SPLIT_DATA_DIR

os.environ.setdefault("MPLCONFIGDIR", str(BASE_DIR / ".mplconfig"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
import torch
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

from src.model import load_checkpoint
from src.recommendations import format_class_display


def plot_confusion_matrix(
    cm: np.ndarray,
    class_names: List[str],
    output_path: Path,
) -> None:
    """Render and save a readable confusion matrix heatmap."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    short_names = [f"{c} - {d}" for c, d in (format_class_display(lbl) for lbl in class_names)]

    fig_size = max(12, len(class_names) * 0.42)
    fig, ax = plt.subplots(figsize=(fig_size, fig_size * 0.88))
    sns.heatmap(
        cm,
        annot=len(class_names) <= 20,
        fmt="d",
        cmap="YlGn",
        xticklabels=short_names,
        yticklabels=short_names,
        ax=ax,
        cbar=True,
    )
    ax.set_title("Test Set Confusion Matrix (Unseen Test Images)", fontsize=14, pad=12)
    ax.set_xlabel("Predicted Class", fontsize=11)
    ax.set_ylabel("True Class", fontsize=11)
    plt.xticks(rotation=90, fontsize=8)
    plt.yticks(rotation=0, fontsize=8)
    plt.tight_layout()
    plt.savefig(output_path, dpi=160)
    plt.close(fig)


def evaluate_model(
    model_path: Path = MODEL_PATH,
    split_dir: Path = SPLIT_DATA_DIR,
    metrics_path: Path = METRICS_PATH,
) -> Dict:
    """Run evaluation on unseen test split and persist metrics + confusion matrix."""
    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at {model_path}. Run train.py first.")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, class_names, img_size, metadata = load_checkpoint(str(model_path), device=device)

    test_transform = transforms.Compose([
        transforms.Resize(img_size if img_size else IMAGE_SIZE),
        transforms.ToTensor(),
    ])
    test_dataset = datasets.ImageFolder(split_dir / "test", transform=test_transform)
    test_loader = DataLoader(test_dataset, batch_size=BATCH_SIZE, shuffle=False, num_workers=0)

    all_preds: List[int] = []
    all_labels: List[int] = []
    pd_preds: List[int] = []
    pd_labels: List[int] = []

    sample_idx = 0
    with torch.no_grad():
        for images, labels in test_loader:
            images = images.to(device)
            logits = model(images)
            preds = logits.argmax(dim=1).cpu().tolist()
            lbls = labels.tolist()
            all_preds.extend(preds)
            all_labels.extend(lbls)

            for p_val, l_val in zip(preds, lbls):
                file_path, _ = test_dataset.samples[sample_idx]
                if Path(file_path).name.startswith("pd_"):
                    pd_preds.append(p_val)
                    pd_labels.append(l_val)
                sample_idx += 1

    acc = float(accuracy_score(all_labels, all_preds))
    prec_macro, rec_macro, f1_macro, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="macro", zero_division=0
    )
    prec_weighted, rec_weighted, f1_weighted, _ = precision_recall_fscore_support(
        all_labels, all_preds, average="weighted", zero_division=0
    )
    pd_acc = float(accuracy_score(pd_labels, pd_preds)) if pd_labels else None

    report_dict = classification_report(
        all_labels,
        all_preds,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )

    cm = confusion_matrix(all_labels, all_preds)
    plot_confusion_matrix(cm, class_names, PLOTS_DIR / "confusion_matrix.png")

    per_class = []
    for raw_name in class_names:
        crop, disease = format_class_display(raw_name)
        cls_stats = report_dict.get(raw_name, {})
        per_class.append({
            "raw_class": raw_name,
            "crop": crop,
            "disease": disease,
            "precision": round(float(cls_stats.get("precision", 0.0)), 4),
            "recall": round(float(cls_stats.get("recall", 0.0)), 4),
            "f1_score": round(float(cls_stats.get("f1-score", 0.0)), 4),
            "support": int(cls_stats.get("support", 0)),
        })

    metrics_payload = {
        "architecture": "EfficientNet-B0 (Transfer Learning)",
        "num_classes": len(class_names),
        "test_samples": len(all_labels),
        "real_world_test_samples": len(pd_labels),
        "real_world_test_accuracy": round(pd_acc, 4) if pd_acc is not None else None,
        "accuracy": round(acc, 4),
        "precision_macro": round(float(prec_macro), 4),
        "recall_macro": round(float(rec_macro), 4),
        "f1_macro": round(float(f1_macro), 4),
        "precision_weighted": round(float(prec_weighted), 4),
        "recall_weighted": round(float(rec_weighted), 4),
        "f1_weighted": round(float(f1_weighted), 4),
        "best_val_acc": metadata.get("best_val_acc"),
        "epochs_trained": metadata.get("epochs_trained"),
        "history": metadata.get("history", {}),
        "per_class": per_class,
    }

    metrics_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")

    print("\n=== Unseen Test Set Evaluation Summary ===")
    print(f"Total Test Samples : {len(all_labels)} (Real-World PlantDoc: {len(pd_labels)})")
    print(f"Overall Accuracy   : {acc * 100:.2f}%")
    if pd_acc is not None:
        print(f"PlantDoc Real Acc  : {pd_acc * 100:.2f}%")
    print(f"Precision (Macro)  : {prec_macro * 100:.2f}% | (Weighted): {prec_weighted * 100:.2f}%")
    print(f"Recall    (Macro)  : {rec_macro * 100:.2f}% | (Weighted): {rec_weighted * 100:.2f}%")
    print(f"F1-Score  (Macro)  : {f1_macro * 100:.2f}% | (Weighted): {f1_weighted * 100:.2f}%")
    return metrics_payload


if __name__ == "__main__":
    evaluate_model()
