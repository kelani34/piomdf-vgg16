"""Dataset builder utilities for preprocessing pipeline."""

from pathlib import Path
from typing import Dict, List

from .binary_to_image import convert_dataset_directory


def build_image_dataset(samples_root: str, images_root: str, resize: bool = True) -> List[Dict]:
    """Convert all binaries under `samples_root` into PNGs under `images_root`."""
    return convert_dataset_directory(samples_root, images_root, resize=resize)


def ensure_split_dirs(base_dir: str) -> None:
    """Create standard split directories (`train`, `val`, `test`)."""
    root = Path(base_dir)
    for split in ("train", "val", "test"):
        (root / split).mkdir(parents=True, exist_ok=True)
