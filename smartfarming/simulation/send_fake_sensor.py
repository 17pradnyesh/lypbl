"""
Simulation script to send fake sensor data to the backend.

Run this after starting the FastAPI server:
    uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

Then execute:
    python simulation/send_fake_sensor.py
"""

from __future__ import annotations

import random
from typing import Dict

import requests


BACKEND_URL = "http://localhost:8000/sensor/ingest"


def generate_payload() -> Dict[str, float]:
    return {
        "temperature_c": random.uniform(18, 40),
        "humidity_percent": random.uniform(25, 85),
        "soil_moisture": random.uniform(0.1, 0.9),
        "light_lux": random.uniform(1000, 20000),
    }


def main() -> None:
    payload = generate_payload()
    print("Sending sensor payload:", payload)
    resp = requests.post(BACKEND_URL, json=payload, timeout=10)
    print("Status:", resp.status_code)
    print("Response:", resp.json())


if __name__ == "__main__":
    main()

