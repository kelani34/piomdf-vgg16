"""Image augmentation helpers for model training."""

from PIL import Image, ImageOps
import numpy as np


def add_gaussian_noise(image: Image.Image, std: float = 8.0) -> Image.Image:
    arr = np.asarray(image).astype(np.float32)
    noise = np.random.normal(0, std, arr.shape)
    noisy = np.clip(arr + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(noisy, mode=image.mode)


def horizontal_flip(image: Image.Image) -> Image.Image:
    return ImageOps.mirror(image)


def zoom_center(image: Image.Image, factor: float = 1.1) -> Image.Image:
    if factor <= 1.0:
        return image.copy()
    w, h = image.size
    nw, nh = int(w / factor), int(h / factor)
    left, top = (w - nw) // 2, (h - nh) // 2
    cropped = image.crop((left, top, left + nw, top + nh))
    return cropped.resize((w, h), Image.LANCZOS)
