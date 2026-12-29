"""Grad-CAM visual explanation heatmap generator for leaf disease localization."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import matplotlib
matplotlib.use("Agg")
import matplotlib.cm as cm
import numpy as np
from PIL import Image
import torch
import torch.nn as nn


def find_last_conv_layer(model: nn.Module) -> Optional[nn.Module]:
    """Locate the final Conv2d layer inside the model for Grad-CAM."""
    last_conv = None
    for module in model.modules():
        if isinstance(module, nn.Conv2d):
            last_conv = module
    return last_conv


def generate_gradcam_overlay(
    model: nn.Module,
    input_tensor: torch.Tensor,
    original_pil: Image.Image,
    class_idx: int,
    device: torch.device,
    output_path: Optional[Path] = None,
    alpha: float = 0.42,
) -> Image.Image:
    """
    Compute a Grad-CAM heatmap for `class_idx` and blend it onto `original_pil`.
    Highlights which spots/lesions on the leaf drove the CNN prediction.
    """
    target_layer = find_last_conv_layer(model)
    if target_layer is None:
        return original_pil.copy()

    activations = []
    gradients = []

    def fwd_hook(_module, _inp, out):
        activations.append(out.detach())

    def bwd_hook(_module, _grad_in, grad_out):
        gradients.append(grad_out[0].detach())

    h1 = target_layer.register_forward_hook(fwd_hook)
    h2 = target_layer.register_full_backward_hook(bwd_hook)

    try:
        model.zero_grad(set_to_none=True)
        x = input_tensor.to(device).requires_grad_(True)
        logits = model(x)
        score = logits[0, class_idx]
        score.backward()
    finally:
        h1.remove()
        h2.remove()

    if not activations or not gradients:
        return original_pil.copy()

    act = activations[0].squeeze(0)  # (C, H, W)
    grad = gradients[0].squeeze(0)   # (C, H, W)
    weights = grad.mean(dim=(1, 2), keepdim=True)  # (C, 1, 1)
    cam = (weights * act).sum(dim=0)
    cam = torch.relu(cam).cpu().numpy()

    if cam.max() > 0:
        cam = cam / cam.max()

    cam_img = Image.fromarray(np.uint8(cam * 255)).resize(original_pil.size, Image.Resampling.BILINEAR)
    cam_norm = np.asarray(cam_img, dtype=np.float32) / 255.0

    heatmap_rgba = cm.get_cmap("jet")(cam_norm)  # (H, W, 4) in [0, 1]
    heatmap_rgb = np.uint8(heatmap_rgba[:, :, :3] * 255)

    base_rgb = np.asarray(original_pil.convert("RGB"), dtype=np.float32)
    blended = np.clip((1.0 - alpha) * base_rgb + alpha * heatmap_rgb.astype(np.float32), 0, 255).astype(np.uint8)
    overlay = Image.fromarray(blended)

    if output_path is not None:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        overlay.save(output_path)

    return overlay
