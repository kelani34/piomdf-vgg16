"""
PIOMDF - Platform Independent Obfuscated Malware Detection Framework
Component 1: Binary-to-Image Preprocessing Pipeline
"""

import os
import sys
import hashlib
import logging
import argparse
from pathlib import Path

import numpy as np
from PIL import Image


logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

TARGET_SIZE = (224, 224)

WIDTH_MAP = [
    (10_240, 32),
    (30_720, 64),
    (61_440, 128),
    (102_400, 256),
    (512_000, 384),
    (float("inf"), 512),
]


def compute_sha256(filepath: str) -> str:
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def get_image_width(file_size_bytes: int) -> int:
    for threshold, width in WIDTH_MAP:
        if file_size_bytes < threshold:
            return width
    return 512


def binary_to_image(filepath: str) -> Image.Image:
    filepath = str(filepath)
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Binary file not found: {filepath}")

    file_size = os.path.getsize(filepath)
    if file_size == 0:
        raise ValueError(f"File is empty: {filepath}")

    with open(filepath, "rb") as f:
        raw_bytes = np.frombuffer(f.read(), dtype=np.uint8)

    width = get_image_width(file_size)
    height = int(np.ceil(len(raw_bytes) / width))

    padded_length = width * height
    if len(raw_bytes) < padded_length:
        padding = np.zeros(padded_length - len(raw_bytes), dtype=np.uint8)
        raw_bytes = np.concatenate([raw_bytes, padding])

    pixel_array = raw_bytes.reshape((height, width))
    return Image.fromarray(pixel_array, mode="L")


def preprocess_for_model(image: Image.Image) -> Image.Image:
    return image.resize(TARGET_SIZE, Image.LANCZOS)


def convert_single_file(input_path: str, output_path: str, resize: bool = True) -> dict:
    metadata = {
        "input_path": input_path,
        "output_path": output_path,
        "status": "error",
        "error": None,
    }

    try:
        file_size = os.path.getsize(input_path)
        sha256 = compute_sha256(input_path)

        image = binary_to_image(input_path)
        original_dims = image.size
        if resize:
            image = preprocess_for_model(image)

        final_dims = image.size
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        image.save(output_path, format="PNG")

        metadata.update(
            {
                "file_size_bytes": file_size,
                "sha256": sha256,
                "original_dimensions": original_dims,
                "final_dimensions": final_dims,
                "status": "success",
            }
        )
    except Exception as exc:
        metadata["error"] = str(exc)
        logger.error("Failed to convert %s: %s", input_path, exc)

    return metadata


def convert_dataset_directory(input_root: str, output_root: str, resize: bool = True) -> list:
    results = []
    input_root = Path(input_root)
    output_root = Path(output_root)

    if not input_root.exists():
        raise FileNotFoundError(f"Input directory not found: {input_root}")

    binary_files = [f for f in input_root.rglob("*") if f.is_file()]
    for input_path in binary_files:
        relative_path = input_path.relative_to(input_root)
        output_path = output_root / relative_path.parent / f"{relative_path.name}.png"
        metadata = convert_single_file(str(input_path), str(output_path), resize)
        results.append(metadata)

    return results


def main():
    parser = argparse.ArgumentParser(description="PIOMDF Binary-to-Image Converter")
    parser.add_argument("--file", type=str, help="Path to a single binary file")
    parser.add_argument("--output", type=str, help="Output path for PNG or dataset output root")
    parser.add_argument("--dataset", type=str, help="Root directory of labelled dataset")
    parser.add_argument("--no-resize", action="store_true", help="Skip resizing to 224x224")
    args = parser.parse_args()

    resize = not args.no_resize
    if args.file and args.output:
        result = convert_single_file(args.file, args.output, resize)
        if result["status"] != "success":
            print(f"Error: {result['error']}")
            sys.exit(1)
        print("Conversion successful")
    elif args.dataset and args.output:
        results = convert_dataset_directory(args.dataset, args.output, resize)
        successful = sum(1 for r in results if r["status"] == "success")
        print(f"Dataset conversion complete: {successful}/{len(results)} files converted.")
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
