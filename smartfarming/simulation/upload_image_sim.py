"""
Simulation script to upload a test leaf image to the backend.

Usage:
    python simulation/upload_image_sim.py path/to/leaf.jpg
"""

from __future__ import annotations

import sys
from pathlib import Path

import requests


BACKEND_URL = "http://localhost:8000/image/predict"


def main(image_path: str) -> None:
    path = Path(image_path)
    if not path.exists():
        raise SystemExit(f"Image not found: {path}")

    with path.open("rb") as f:
        files = {"file": (path.name, f, "image/jpeg")}
        resp = requests.post(BACKEND_URL, files=files, timeout=20)

    print("Status:", resp.status_code)
    print("Response:", resp.json())


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python simulation/upload_image_sim.py path/to/leaf.jpg")
    main(sys.argv[1])

