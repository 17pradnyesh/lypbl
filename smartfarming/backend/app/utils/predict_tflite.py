"""
Utilities for running predictions using a TensorFlow Lite (.tflite) model.

This module is designed for Raspberry Pi / edge deployment. During local
development it can share most of its interface with `predict_h5.py` so
the rest of the system does not need to change when switching between
online and offline modes.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict

from PIL import Image


# Point to the tflite file placed in the repository under `smartfarming/model/`.
# The file in this project is named `leaf_disease_model2.tflite`.
# Resolve relative to the package root (parents[3] → smartfarming folder).
MODEL_PATH = Path(__file__).resolve().parents[3] / "model" / "leaf_disease_model2.tflite"


@dataclass
class TFLitePredictionResult:
    plant: str
    disease: str
    confidence: float
    severity: str
    health_score: float
    extra_metrics: Dict[str, Any]


_interpreter = None  # lazy-loaded TFLite interpreter


def load_interpreter() -> None:
    """
    Lazily load the TensorFlow Lite interpreter.

    Add your `tflite_runtime.Interpreter` or `tf.lite.Interpreter` code
    here once the model file is available on disk.
    """
    global _interpreter
    if _interpreter is not None:
        return

    if not MODEL_PATH.exists():
        # If model file isn't available, keep returning a mock interpreter so
        # the rest of the app can still function for development.
        _interpreter = "mock-interpreter"
        return

    # Try to import a lightweight TFLite runtime first (common on Pi). If
    # not available, try the TensorFlow bundled interpreter. If both are
    # missing we fall back to a mock interpreter.
    try:
        from tflite_runtime.interpreter import Interpreter

        _interpreter = Interpreter(model_path=str(MODEL_PATH))
        _interpreter.allocate_tensors()
        return
    except Exception:
        pass

    try:
        # TensorFlow may not be installed in edge environments; this is a best-effort.
        from tensorflow.lite import Interpreter

        _interpreter = Interpreter(model_path=str(MODEL_PATH))
        _interpreter.allocate_tensors()
        return
    except Exception:
        # Fallback to a mock interpreter if real TFLite interpreter isn't available.
        _interpreter = "mock-interpreter"
        return


def predict_image(image: Image.Image) -> Dict[str, Any]:
    """
    Run prediction using the TFLite interpreter and return a dictionary
    with all fields required by the API contract.
    """
    load_interpreter()

    # TODO: replace this with real preprocessing + TFLite inference.
    width, height = image.size
    size_score = min(width, height) / max(width, height)

    return {
        "plant": "Tomato",
        "disease": "Late Blight",
        "confidence": 0.81,
        "severity": "Mild",
        "health_score": 72.0,
        "extra_metrics": {
            "normalized_size_ratio": round(size_score, 2),
            "spot_count": 8,
            "color_stress_index": 0.31,
        },
    }

