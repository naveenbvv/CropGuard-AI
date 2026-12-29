"""CNN architectures (Transfer Learning EfficientNet-B0 + custom CropDiseaseCNN)."""

from __future__ import annotations

from typing import List, Tuple

import torch
import torch.nn as nn
from torchvision import models


class CropDiseaseCNN(nn.Module):
    """Custom 5-block CNN kept for reference and backward checkpoint compatibility."""

    def __init__(self, num_classes: int, dropout_rate: float = 0.4) -> None:
        super().__init__()
        self.num_classes = num_classes
        self.features = nn.Sequential(
            nn.Conv2d(3, 32, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(32),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(32, 64, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(64),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(64, 128, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(128),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(128, 256, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
            nn.Conv2d(256, 256, kernel_size=3, padding=1, bias=False),
            nn.BatchNorm2d(256),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=2, stride=2),
        )
        self.pool = nn.AdaptiveAvgPool2d((4, 4))
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Dropout(p=dropout_rate),
            nn.Linear(256 * 4 * 4, 512),
            nn.ReLU(inplace=True),
            nn.Dropout(p=dropout_rate),
            nn.Linear(512, num_classes),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = self.features(x)
        x = self.pool(x)
        return self.classifier(x)


class EfficientNetCropClassifier(nn.Module):
    """
    Transfer Learning classifier built on ImageNet-pretrained EfficientNet-B0.
    Applies ImageNet mean/std normalization inside forward() so [0, 1] tensors work seamlessly.
    """

    def __init__(self, num_classes: int, pretrained: bool = True, dropout_rate: float = 0.35) -> None:
        super().__init__()
        self.num_classes = num_classes
        weights = models.EfficientNet_B0_Weights.DEFAULT if pretrained else None
        backbone = models.efficientnet_b0(weights=weights)
        in_features = backbone.classifier[1].in_features
        backbone.classifier = nn.Sequential(
            nn.Dropout(p=dropout_rate, inplace=True),
            nn.Linear(in_features, num_classes),
        )
        self.backbone = backbone

        self.register_buffer(
            "img_mean",
            torch.tensor([0.485, 0.456, 0.406], dtype=torch.float32).view(1, 3, 1, 1),
        )
        self.register_buffer(
            "img_std",
            torch.tensor([0.229, 0.224, 0.225], dtype=torch.float32).view(1, 3, 1, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = (x - self.img_mean) / self.img_std
        return self.backbone(x)


def build_model(arch: str, num_classes: int, pretrained: bool = True) -> nn.Module:
    if arch == "efficientnet_b0":
        return EfficientNetCropClassifier(num_classes=num_classes, pretrained=pretrained)
    if arch == "custom_cnn":
        return CropDiseaseCNN(num_classes=num_classes)
    raise ValueError(f"Unsupported model architecture: {arch}")


def save_checkpoint(
    model: nn.Module,
    class_names: List[str],
    image_size: Tuple[int, int],
    path: str,
    arch: str = "efficientnet_b0",
    extra_metadata: dict | None = None,
) -> None:
    """Save trained model weights and metadata to disk."""
    payload = {
        "arch": arch,
        "model_state_dict": model.state_dict(),
        "class_names": class_names,
        "num_classes": len(class_names),
        "image_size": list(image_size),
    }
    if extra_metadata:
        payload["metadata"] = extra_metadata
    torch.save(payload, path)


def load_checkpoint(
    path: str,
    device: torch.device | None = None,
) -> Tuple[nn.Module, List[str], Tuple[int, int], dict]:
    """Load trained model weights and metadata from disk."""
    if device is None:
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    checkpoint = torch.load(path, map_location=device, weights_only=False)
    class_names: List[str] = checkpoint["class_names"]
    image_size = tuple(checkpoint.get("image_size", [224, 224]))
    arch = checkpoint.get("arch", "custom_cnn")

    model = build_model(arch=arch, num_classes=len(class_names), pretrained=False)
    model.load_state_dict(checkpoint["model_state_dict"])
    model.to(device)
    model.eval()
    return model, class_names, (int(image_size[0]), int(image_size[1])), checkpoint.get("metadata", {})
