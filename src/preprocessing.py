"""Image validation and preprocessing pipeline (Algorithm 1)."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from typing import Tuple

import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError
import torch

from config import ALLOWED_EXTENSIONS, IMAGE_SIZE, MAX_CONTENT_LENGTH


class ImageValidationError(ValueError):
    """Raised when an uploaded or input file fails image validation."""


def is_allowed_filename(filename: str) -> bool:
    """Return True if filename has an allowed image extension."""
    if not filename or "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in ALLOWED_EXTENSIONS


def validate_and_load_image(source: str | Path | bytes) -> Image.Image:
    """Validate an image file path or raw bytes and return an RGB PIL Image."""
    try:
        if isinstance(source, (str, Path)):
            path = Path(source)
            if not path.is_file():
                raise ImageValidationError("Image file does not exist.")
            if not is_allowed_filename(path.name):
                raise ImageValidationError(
                    f"Unsupported file format. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}."
                )
            if path.stat().st_size == 0:
                raise ImageValidationError("Uploaded image file is empty.")
            if path.stat().st_size > MAX_CONTENT_LENGTH:
                raise ImageValidationError("Image exceeds maximum allowed size of 10 MB.")
            raw_bytes = path.read_bytes()
        elif isinstance(source, (bytes, bytearray)):
            if len(source) == 0:
                raise ImageValidationError("Uploaded image file is empty.")
            if len(source) > MAX_CONTENT_LENGTH:
                raise ImageValidationError("Image exceeds maximum allowed size of 10 MB.")
            raw_bytes = bytes(source)
        else:
            raise ImageValidationError("Unsupported image input type.")

        # Verify image integrity first, then reopen for pixel decoding
        with Image.open(BytesIO(raw_bytes)) as img_check:
            img_check.verify()

        with Image.open(BytesIO(raw_bytes)) as img:
            img = ImageOps.exif_transpose(img)
            rgb_img = img.convert("RGB")
            rgb_img.load()
            if rgb_img.width < 16 or rgb_img.height < 16:
                raise ImageValidationError("Image dimensions are too small for leaf analysis.")
            return rgb_img
    except ImageValidationError:
        raise
    except (UnidentifiedImageError, OSError, SyntaxError) as exc:
        raise ImageValidationError("Invalid or corrupted image file. Please upload a valid leaf photograph.") from exc


def preprocess_image_to_array(
    image: Image.Image,
    target_size: Tuple[int, int] = IMAGE_SIZE,
) -> np.ndarray:
    """
    Preprocess a PIL RGB image into a normalized float32 NumPy array (H, W, 3) in [0, 1].
    Matches Algorithm 1: resize -> RGB -> normalize [0, 1] -> NumPy array.
    """
    if image.mode != "RGB":
        image = image.convert("RGB")
    resized = image.resize(target_size, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32) / 255.0
    return arr


def array_to_tensor(arr: np.ndarray) -> torch.Tensor:
    """Convert normalized (H, W, 3) NumPy array to (1, 3, H, W) PyTorch tensor."""
    chw = np.transpose(arr, (2, 0, 1))
    return torch.from_numpy(chw).unsqueeze(0).contiguous()


def preprocess_for_inference(
    source: str | Path | bytes,
    target_size: Tuple[int, int] = IMAGE_SIZE,
) -> Tuple[torch.Tensor, np.ndarray, Image.Image]:
    """Validate, load, and preprocess an image for CNN inference."""
    pil_img = validate_and_load_image(source)
    norm_arr = preprocess_image_to_array(pil_img, target_size=target_size)
    tensor = array_to_tensor(norm_arr)
    return tensor, norm_arr, pil_img
