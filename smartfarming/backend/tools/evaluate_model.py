"""
Evaluate a trained Keras (.h5) model on a labeled image directory.

Usage (PowerShell):
    cd backend
    .venv\Scripts\Activate.ps1
    python tools/evaluate_model.py --model ../model/leaf_disease_model2.h5 --data ../some_labeled_test_dir --out diagnostics/results.csv --misclassified diagnostics/misclassified

Expect labeled data directory layout:
    some_labeled_test_dir/
        Tomato_Late_blight/
            img1.jpg
            img2.jpg
        Tomato_healthy/
            img3.jpg

Notes:
- The script uses the class order in `app/utils/predict_h5.py` (CLASS_NAMES) to decode indices.
- It writes a CSV with columns: filename,true_label,pred_label,pred_confidence
- Misclassified images are copied to the --misclassified folder with a CSV that explains the failure.
"""
from __future__ import annotations

import argparse
import csv
import os
import shutil
from pathlib import Path
from typing import Tuple, List

from PIL import Image
import numpy as np

# Import CLASS_NAMES so predicted indices map to the same labels used during training
from app.utils import predict_h5


def infer_target_size_from_model(model) -> Tuple[int, int]:
    input_shape = getattr(model, "input_shape", None)
    if not input_shape or len(input_shape) < 4:
        return 224, 224
    height, width = input_shape[1], input_shape[2]
    if height is None or width is None:
        return 224, 224
    return int(height), int(width)


def preprocess_image(img: Image.Image, target_size: Tuple[int, int]) -> np.ndarray:
    img = img.convert("RGB").resize((target_size[1], target_size[0]))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return np.expand_dims(arr, axis=0)


def find_image_files(data_dir: Path) -> List[Tuple[Path, str]]:
    pairs: List[Tuple[Path, str]] = []
    for class_dir in sorted([p for p in data_dir.iterdir() if p.is_dir()]):
        class_label = class_dir.name
        for ext in ("*.jpg", "*.jpeg", "*.png", "*.bmp"):
            for f in class_dir.glob(ext):
                pairs.append((f, class_label))
    return pairs


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True, help="Path to .h5 Keras model file")
    p.add_argument("--data", required=True, help="Path to labeled data directory (subfolders per class)")
    p.add_argument("--out", required=True, help="Output CSV path")
    p.add_argument("--misclassified", required=False, help="Directory to copy misclassified images into")
    p.add_argument("--max-samples", type=int, default=0, help="If >0, only evaluate up to max samples")
    args = p.parse_args()

    model_path = Path(args.model)
    data_dir = Path(args.data)
    out_csv = Path(args.out)
    mis_dir = Path(args.misclassified) if args.misclassified else None

    if not model_path.exists():
        raise SystemExit(f"Model file not found: {model_path}")
    if not data_dir.exists() or not data_dir.is_dir():
        raise SystemExit(f"Data directory not found or not a directory: {data_dir}")

    # Lazy import Keras loader so script fails fast if TF isn't installed.
    try:
        from tensorflow.keras.models import load_model as keras_load_model
    except Exception as exc:
        raise SystemExit("TensorFlow not installed or cannot be imported. Install tensorflow to run this script.") from exc

    print(f"Loading model from {model_path} ...")
    model = keras_load_model(str(model_path))
    target_size = infer_target_size_from_model(model)
    print(f"Inferred target size: {target_size}")

    items = find_image_files(data_dir)
    if args.max_samples and args.max_samples > 0:
        items = items[: args.max_samples]

    if not items:
        raise SystemExit("No image files found in data directory subfolders.")

    out_csv.parent.mkdir(parents=True, exist_ok=True)
    if mis_dir:
        mis_dir.mkdir(parents=True, exist_ok=True)

    class_names = predict_h5.CLASS_NAMES

    with out_csv.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["filename", "true_label", "pred_label", "pred_confidence"])

        total = 0
        correct = 0
        for img_path, true_label in items:
            total += 1
            try:
                img = Image.open(img_path)
            except Exception:
                print(f"Warning: failed to open {img_path}; skipping")
                continue

            batch = preprocess_image(img, target_size)
            preds = model.predict(batch)
            probs = preds[0]
            idx = int(np.argmax(probs))
            confidence = float(probs[idx])
            pred_label = class_names[idx]

            writer.writerow([str(img_path), true_label, pred_label, f"{confidence:.6f}"])

            # Consider a match if the true folder name appears inside the raw label or vice-versa
            matched = False
            tl = true_label.replace(" ", "_")
            pl = pred_label.replace(" ", "_")
            if tl.lower() in pl.lower() or pl.lower() in tl.lower():
                matched = True

            if matched:
                correct += 1
            else:
                if mis_dir:
                    dest = mis_dir / f"{total:05d}__true={tl}__pred={pl}{img_path.suffix}"
                    try:
                        shutil.copy2(img_path, dest)
                    except Exception:
                        pass

    acc = correct / total if total else 0.0
    print(f"Evaluated {total} images. Approximate matching accuracy: {acc:.3%}")
    print(f"CSV written to {out_csv}")
    if mis_dir:
        print(f"Misclassified images copied to {mis_dir}")


if __name__ == "__main__":
    main()
