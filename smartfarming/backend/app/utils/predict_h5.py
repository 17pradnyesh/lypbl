"""
Utilities for running predictions using the full TensorFlow (.h5) model.

Wire this module to your trained model once it is exported from the
Colab notebook. For now it returns a mocked response shaped according to
the PRD so the rest of the system can be developed and tested.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Tuple

import numpy as np
from PIL import Image


# Point to your existing trained model
MODEL_PATH = (
    Path(__file__).resolve().parent.parent.parent / "model" / "leaf_disease_model2.h5"
)

# Class labels from your training pipeline
CLASS_NAMES: List[str] = [
    "Pepper__bell___Bacterial_spot",
    "Pepper__bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Tomato_Bacterial_spot",
    "Tomato_Early_blight",
    "Tomato_Late_blight",
    "Tomato_Leaf_Mold",
    "Tomato_Septoria_leaf_spot",
    "Tomato_Spider_mites_Two_spotted_spider_mite",
    "Tomato__Target_Spot",
    "Tomato__Tomato_YellowLeaf__Curl_Virus",
    "Tomato__Tomato_mosaic_virus",
    "Tomato_healthy",
]

_model = None  # lazy-loaded TensorFlow model


def load_model() -> None:
    """
    Lazily load the TensorFlow .h5 model.
    """
    global _model
    if _model is not None:
        return

    if not MODEL_PATH.exists():
        raise FileNotFoundError(f"Model file not found at {MODEL_PATH}")

    from tensorflow.keras.models import load_model as keras_load_model

    _model = keras_load_model(MODEL_PATH)


def _get_target_size() -> Tuple[int, int]:
    """
    Infer the expected (height, width) from the model's input shape.

    Many Keras image models have input_shape like (None, H, W, 3).
    """
    assert _model is not None
    input_shape = getattr(_model, "input_shape", None)
    if not input_shape or len(input_shape) < 4:
        # Fallback to a common default if shape is not available.
        return (224, 224)

    height, width = input_shape[1], input_shape[2]
    if height is None or width is None:
        return (224, 224)
    return int(height), int(width)


def _preprocess(image: Image.Image) -> np.ndarray:
    """
    Resize and normalize image into a batch tensor suitable for the model.

    Adjusted dynamically based on the model's input shape.
    """
    target_size = _get_target_size()
    img = image.convert("RGB").resize(target_size)
    arr = np.asarray(img, dtype=np.float32) / 255.0
    # shape: (1, H, W, C)
    return np.expand_dims(arr, axis=0)


def _decode_class(idx: int, confidence: float) -> Dict[str, Any]:
    raw_label = CLASS_NAMES[idx]

    # Derive plant and disease names from the label pattern
    if raw_label.startswith("Tomato_"):
        plant = "Tomato"
        disease = raw_label.replace("Tomato_", "").replace("__", " ").replace("_", " ")
    elif raw_label.startswith("Potato___"):
        plant = "Potato"
        disease = raw_label.replace("Potato___", "").replace("__", " ").replace("_", " ")
    elif raw_label.startswith("Pepper__bell___"):
        plant = "Pepper (bell)"
        disease = raw_label.replace("Pepper__bell___", "").replace("__", " ").replace("_", " ")
    else:
        # Fallback – split on first double underscore / underscore
        parts = raw_label.split("___", maxsplit=1)
        plant = parts[0].replace("_", " ")
        disease = parts[1].replace("_", " ") if len(parts) > 1 else "Unknown"

    # Health score and severity heuristic
    is_healthy = "healthy" in raw_label.lower()
    if is_healthy:
        health_score = 95.0
        severity = "None"
    else:
        # Map high confidence disease → lower health score
        # confidence in [0,1] → penalty in [20, 70]
        penalty = 20.0 + confidence * 50.0
        health_score = max(0.0, 100.0 - penalty)

        if confidence < 0.4:
            severity = "Mild"
        elif confidence < 0.7:
            severity = "Moderate"
        else:
            severity = "Severe"

    return {
        "plant": plant,
        "disease": disease,
        "health_score": float(health_score),
        "severity": severity,
        "raw_label": raw_label,
    }


def predict_image(image: Image.Image) -> Dict[str, Any]:
    """
    Run prediction on a PIL image and return a dictionary with all
    fields required by the API contract.
    """
    load_model()

    batch = _preprocess(image)
    preds = _model.predict(batch)
    # assume shape (1, num_classes)
    probs = preds[0]
    class_idx = int(np.argmax(probs))
    confidence = float(probs[class_idx])

    decoded = _decode_class(class_idx, confidence)

    return {
        "plant": decoded["plant"],
        "disease": decoded["disease"],
        "confidence": confidence,
        "severity": decoded["severity"],
        "health_score": decoded["health_score"],
        "extra_metrics": {
            "raw_label": decoded["raw_label"],
            "class_index": class_idx,
            "num_classes": len(CLASS_NAMES),
        },
    }

