"""PlantVillage + matching PlantDoc real-world dataset preparation (exact 38 classes)."""

from __future__ import annotations

import json
import random
import shutil
import subprocess
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, UnidentifiedImageError
from tqdm import tqdm

from config import (
    CLASS_NAMES_PATH,
    MODELS_DIR,
    PLANTDOC_DIR,
    RANDOM_SEED,
    RAW_DATA_DIR,
    SAMPLES_DIR,
    SPLIT_DATA_DIR,
    TEST_RATIO,
    TRAIN_RATIO,
)

PLANTVILLAGE_REPO = "https://github.com/spMohanty/PlantVillage-Dataset.git"

# Exact mapping of PlantDoc real-world leaf folders to the EXISTING 38 PlantVillage classes.
# No new crops or classes are added.
PLANTDOC_TO_PLANTVILLAGE: Dict[str, str] = {
    "Apple Scab Leaf": "Apple___Apple_scab",
    "Apple leaf": "Apple___healthy",
    "Apple rust leaf": "Apple___Cedar_apple_rust",
    "Bell_pepper leaf": "Pepper,_bell___healthy",
    "Bell_pepper leaf spot": "Pepper,_bell___Bacterial_spot",
    "Blueberry leaf": "Blueberry___healthy",
    "Cherry leaf": "Cherry_(including_sour)___healthy",
    "Corn Gray leaf spot": "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn leaf blight": "Corn_(maize)___Northern_Leaf_Blight",
    "Corn rust leaf": "Corn_(maize)___Common_rust_",
    "Peach leaf": "Peach___healthy",
    "Potato leaf early blight": "Potato___Early_blight",
    "Potato leaf late blight": "Potato___Late_blight",
    "Raspberry leaf": "Raspberry___healthy",
    "Soyabean leaf": "Soybean___healthy",
    "Squash Powdery mildew leaf": "Squash___Powdery_mildew",
    "Strawberry leaf": "Strawberry___healthy",
    "Tomato Early blight leaf": "Tomato___Early_blight",
    "Tomato Septoria leaf spot": "Tomato___Septoria_leaf_spot",
    "Tomato leaf": "Tomato___healthy",
    "Tomato leaf bacterial spot": "Tomato___Bacterial_spot",
    "Tomato leaf late blight": "Tomato___Late_blight",
    "Tomato leaf mosaic virus": "Tomato___Tomato_mosaic_virus",
    "Tomato leaf yellow virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato mold leaf": "Tomato___Leaf_Mold",
    "Tomato two spotted spider mites leaf": "Tomato___Spider_mites Two-spotted_spider_mite",
    "grape leaf": "Grape___healthy",
    "grape leaf black rot": "Grape___Black_rot",
}


def download_plantvillage_color(target_dir: Path = RAW_DATA_DIR) -> Path:
    """Download raw/color directory of spMohanty/PlantVillage-Dataset via sparse checkout."""
    if target_dir.exists() and len([p for p in target_dir.iterdir() if p.is_dir()]) >= 38:
        return target_dir

    clone_tmp = target_dir.parent / "_pv_git_tmp"
    if clone_tmp.exists():
        shutil.rmtree(clone_tmp, ignore_errors=True)

    target_dir.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["git", "clone", "--depth", "1", "--filter=blob:none", "--sparse", PLANTVILLAGE_REPO, str(clone_tmp)],
        check=True,
    )
    subprocess.run(
        ["git", "-C", str(clone_tmp), "sparse-checkout", "set", "raw/color"],
        check=True,
    )
    src_color = clone_tmp / "raw" / "color"
    if target_dir.exists():
        shutil.rmtree(target_dir, ignore_errors=True)
    shutil.move(str(src_color), str(target_dir))
    shutil.rmtree(clone_tmp, ignore_errors=True)
    return target_dir


def verify_and_collect_images(raw_dir: Path = RAW_DATA_DIR) -> Tuple[Dict[str, List[Path]], int]:
    """Scan class subdirectories, verify image readability, and return valid paths per class."""
    valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    class_files: Dict[str, List[Path]] = {}
    corrupt_count = 0

    class_dirs = sorted([p for p in raw_dir.iterdir() if p.is_dir()], key=lambda p: p.name)
    for class_dir in tqdm(class_dirs, desc="Verifying dataset images"):
        valid_paths: List[Path] = []
        for file_path in sorted(class_dir.iterdir()):
            if not file_path.is_file() or file_path.suffix.lower() not in valid_exts:
                continue
            try:
                with Image.open(file_path) as img:
                    img.verify()
                valid_paths.append(file_path)
            except (UnidentifiedImageError, OSError, SyntaxError):
                corrupt_count += 1
        if valid_paths:
            class_files[class_dir.name] = valid_paths

    return class_files, corrupt_count


def _copy_plantdoc_into_splits(split_dir: Path, plantdoc_dir: Path = PLANTDOC_DIR) -> int:
    """
    Merge real-world PlantDoc photos into existing PlantVillage train/val/test splits
    under `pd_` filename prefixes so real-world examples can be weighted during training.
    """
    if not plantdoc_dir.exists():
        return 0

    valid_exts = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
    copied = 0
    rng = random.Random(RANDOM_SEED)

    # PlantDoc has train/ and test/ folders
    train_root = plantdoc_dir / "train"
    test_root = plantdoc_dir / "test"

    if train_root.exists():
        for pd_cls_dir in sorted(train_root.iterdir()):
            if not pd_cls_dir.is_dir():
                continue
            pv_cls = PLANTDOC_TO_PLANTVILLAGE.get(pd_cls_dir.name)
            if not pv_cls:
                continue
            files = [p for p in sorted(pd_cls_dir.iterdir()) if p.is_file() and p.suffix.lower() in valid_exts]
            rng.shuffle(files)
            n_val = max(1, int(len(files) * 0.15)) if len(files) >= 5 else 0
            val_files = files[:n_val]
            train_files = files[n_val:]

            for subset_name, subset in (("train", train_files), ("val", val_files)):
                dst_dir = split_dir / subset_name / pv_cls
                dst_dir.mkdir(parents=True, exist_ok=True)
                for idx, src in enumerate(subset):
                    try:
                        with Image.open(src) as img:
                            img.verify()
                        shutil.copy2(src, dst_dir / f"pd_{subset_name}_{idx}_{src.name}")
                        copied += 1
                    except (UnidentifiedImageError, OSError, SyntaxError):
                        continue

    if test_root.exists():
        for pd_cls_dir in sorted(test_root.iterdir()):
            if not pd_cls_dir.is_dir():
                continue
            pv_cls = PLANTDOC_TO_PLANTVILLAGE.get(pd_cls_dir.name)
            if not pv_cls:
                continue
            dst_dir = split_dir / "test" / pv_cls
            dst_dir.mkdir(parents=True, exist_ok=True)
            for idx, src in enumerate(sorted(pd_cls_dir.iterdir())):
                if not src.is_file() or src.suffix.lower() not in valid_exts:
                    continue
                try:
                    with Image.open(src) as img:
                        img.verify()
                    shutil.copy2(src, dst_dir / f"pd_test_{idx}_{src.name}")
                    copied += 1
                except (UnidentifiedImageError, OSError, SyntaxError):
                    continue

    return copied


def refresh_diverse_samples(split_dir: Path = SPLIT_DATA_DIR) -> None:
    """Populate static/samples with diverse unseen crop samples from test set."""
    SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
    for old in SAMPLES_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    preferred = [
        "Apple___Apple_scab",
        "Corn_(maize)___Northern_Leaf_Blight",
        "Grape___Black_rot",
        "Orange___Haunglongbing_(Citrus_greening)",
        "Pepper,_bell___Bacterial_spot",
        "Potato___Early_blight",
        "Potato___Late_blight",
        "Squash___Powdery_mildew",
        "Strawberry___Leaf_scorch",
        "Tomato___Early_blight",
        "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
        "Tomato___healthy",
    ]
    test_root = split_dir / "test"
    for cls_name in preferred:
        cls_dir = test_root / cls_name
        if not cls_dir.exists():
            continue
        candidates = sorted(cls_dir.iterdir())
        # Prefer a real-world pd_ sample if available so demo samples show real captures too
        pd_candidates = [p for p in candidates if p.name.startswith("pd_")]
        pick = pd_candidates[0] if pd_candidates else (candidates[0] if candidates else None)
        if pick:
            shutil.copy2(pick, SAMPLES_DIR / f"{cls_name}{pick.suffix.lower()}")


def prepare_splits(
    raw_dir: Path = RAW_DATA_DIR,
    split_dir: Path = SPLIT_DATA_DIR,
    max_per_class: int | None = None,
    seed: int = RANDOM_SEED,
    force_rebuild: bool = False,
) -> Dict[str, Dict[str, int]]:
    """
    Create stratified train/val/test splits for the exact 38 PlantVillage classes
    and merge matching PlantDoc real-world photos.
    """
    train_dir = split_dir / "train"
    val_dir = split_dir / "val"
    test_dir = split_dir / "test"

    if not force_rebuild and train_dir.exists() and val_dir.exists() and test_dir.exists():
        existing_classes = sorted([p.name for p in train_dir.iterdir() if p.is_dir()])
        if len(existing_classes) == 38:
            # Ensure PlantDoc images are merged if not already present
            has_pd = any(train_dir.glob("*/pd_*"))
            if not has_pd and PLANTDOC_DIR.exists():
                added = _copy_plantdoc_into_splits(split_dir)
                print(f"[Dataset] Merged {added} real-world PlantDoc images into existing 38-class splits.")
            refresh_diverse_samples(split_dir)
            MODELS_DIR.mkdir(parents=True, exist_ok=True)
            CLASS_NAMES_PATH.write_text(json.dumps(existing_classes, indent=2), encoding="utf-8")
            return {}

    if split_dir.exists():
        shutil.rmtree(split_dir, ignore_errors=True)

    class_files, corrupt_count = verify_and_collect_images(raw_dir)
    if not class_files:
        raise RuntimeError(f"No valid class image folders found in {raw_dir}")

    print(f"[Dataset] Verified {sum(len(v) for v in class_files.values())} PlantVillage images across {len(class_files)} classes (skipped {corrupt_count}).")

    rng = random.Random(seed)
    stats: Dict[str, Dict[str, int]] = {}
    class_names = sorted(class_files.keys())

    for split_name in ("train", "val", "test"):
        (split_dir / split_name).mkdir(parents=True, exist_ok=True)

    for cls_name in tqdm(class_names, desc="Creating stratified splits"):
        paths = list(class_files[cls_name])
        rng.shuffle(paths)
        if max_per_class is not None and len(paths) > max_per_class:
            paths = paths[:max_per_class]

        n = len(paths)
        n_train = max(1, int(n * TRAIN_RATIO))
        n_val = max(1, int(n * VAL_RATIO))
        if n_train + n_val >= n:
            n_train = max(1, n - 2)
            n_val = 1

        split_map = {
            "train": paths[:n_train],
            "val": paths[n_train : n_train + n_val],
            "test": paths[n_train + n_val :],
        }
        for split_name, subset in split_map.items():
            cls_out = split_dir / split_name / cls_name
            cls_out.mkdir(parents=True, exist_ok=True)
            for src_path in subset:
                shutil.copy2(src_path, cls_out / src_path.name)

        stats[cls_name] = {
            "train": len(split_map["train"]),
            "val": len(split_map["val"]),
            "test": len(split_map["test"]),
        }

    added_pd = _copy_plantdoc_into_splits(split_dir)
    print(f"[Dataset] Merged {added_pd} real-world PlantDoc images into matching classes.")
    refresh_diverse_samples(split_dir)

    MODELS_DIR.mkdir(parents=True, exist_ok=True)
    CLASS_NAMES_PATH.write_text(json.dumps(class_names, indent=2), encoding="utf-8")
    return stats
