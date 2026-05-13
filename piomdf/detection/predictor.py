"""Prediction utilities for PIOMDF detection component."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import numpy as np

from piomdf.analysis.obfuscation import analyze_obfuscation
from piomdf.preprocessing.binary_to_image import (
    binary_to_image,
    compute_sha256,
    preprocess_for_model,
)


DEFAULT_MODEL_PATH = Path("models/final/piomdf_vgg16.keras")
DEFAULT_WEIGHTS_PATH = Path("models/final/piomdf_vgg16.weights.h5")


def load_detection_model(
    model_path: str | Path = DEFAULT_MODEL_PATH,
    weights_path: str | Path = DEFAULT_WEIGHTS_PATH,
) -> Any:
    """Load the trained PIOMDF model, falling back to architecture+weights if needed."""
    model_path = Path(model_path)
    weights_path = Path(weights_path)

    if model_path.exists():
        import tensorflow as tf  # type: ignore

        return tf.keras.models.load_model(model_path)

    if weights_path.exists():
        from piomdf.detection.model import build_vgg16_transfer_model

        model = build_vgg16_transfer_model()
        model.load_weights(weights_path)
        return model

    raise FileNotFoundError(
        f"No trained PIOMDF model found. Expected {model_path} or {weights_path}."
    )


def image_array_from_binary(filepath: str | Path) -> np.ndarray:
    """Convert a binary file into the 224x224 grayscale array used for inference."""
    raw_image = binary_to_image(str(filepath))
    processed_image = preprocess_for_model(raw_image)
    return np.array(processed_image)


def predict_binary(filepath: str | Path, model: Any) -> Dict[str, float | str]:
    """Run trained-model inference for a binary file."""
    from piomdf.detection.model import predict_malware

    image_array = image_array_from_binary(filepath)
    prediction = predict_malware(image_array, model)
    return {
        "label": prediction["classification"],
        "score": prediction["confidence"],
        "classification": prediction["classification"],
        "confidence": prediction["confidence"],
    }


def scan_binary(
    filepath: str | Path,
    model: Any | None = None,
    model_path: str | Path = DEFAULT_MODEL_PATH,
    weights_path: str | Path = DEFAULT_WEIGHTS_PATH,
) -> dict:
    """Run metadata, obfuscation analysis, and model inference for one binary."""
    path = Path(filepath)
    if model is None:
        model = load_detection_model(model_path=model_path, weights_path=weights_path)

    prediction = predict_binary(path, model)
    return {
        "filename": path.name,
        "file_size_bytes": path.stat().st_size,
        "sha256": compute_sha256(str(path)),
        "classification": prediction["classification"],
        "confidence": prediction["confidence"],
        "obfuscation": analyze_obfuscation(str(path)),
        "model_path": str(model_path if Path(model_path).exists() else weights_path),
    }


def predict(image_path: str) -> Dict[str, float | str]:
    """
    Backward-compatible single-path prediction helper.

    If trained weights are not available in the local environment, return the historic
    unknown verdict instead of importing TensorFlow.
    """
    try:
        return predict_binary(image_path, load_detection_model())
    except (FileNotFoundError, ImportError, ModuleNotFoundError):
        return {"image_path": image_path, "label": "unknown", "score": 0.0}
