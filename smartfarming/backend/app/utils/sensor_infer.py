from __future__ import annotations

import random
from datetime import datetime, timezone
from typing import Any, Dict, Tuple


def generate_fake_sensor_payload() -> Dict[str, float]:
    """
    Demo generator for IoT sensor values.

    This is still available, but for "predict" we use a correlated generator
    so the sensor data matches the disease prediction (less "fake-looking").
    """
    return {
        "temperature_c": random.uniform(18, 40),
        "humidity_percent": random.uniform(25, 85),
        "soil_moisture": random.uniform(0.1, 0.9),
        "light_lux": random.uniform(1000, 20000),
    }


def generate_sensor_payload_matching_disease(
    disease_health_score: float,
    disease_severity: str,
) -> Dict[str, float]:
    """
    Generate sensor values correlated with the disease prediction.

    This is ONLY for demo mode (until real IoT sensor readings are used).
    """
    severity = (disease_severity or "").lower()
    disease_health_score = float(disease_health_score)

    # Category by disease severity / health.
    if severity in ("none", "healthy") or disease_health_score >= 80:
        # Healthy leaf -> good environmental conditions.
        temperature_c = random.uniform(22, 30)
        humidity_percent = random.uniform(45, 70)
        soil_moisture = random.uniform(0.35, 0.65)
        light_lux = random.uniform(8000, 16000)
    elif severity in ("mild", "moderate") or disease_health_score >= 50:
        # Mild/moderate leaf damage -> slightly stressed conditions.
        # Keep one parameter occasionally drifting outside "good" bounds.
        temperature_c = random.uniform(16, 34)
        if random.random() < 0.5:
            temperature_c = random.uniform(14, 36)  # near edges

        humidity_percent = random.uniform(30, 80)
        if random.random() < 0.35:
            humidity_percent = random.choice([random.uniform(20, 29.0), random.uniform(81.0, 90.0)])

        soil_moisture = random.uniform(0.25, 0.75)
        if random.random() < 0.35:
            soil_moisture = random.choice([random.uniform(0.15, 0.22), random.uniform(0.78, 0.88)])

        light_lux = random.uniform(3000, 14000)
        if random.random() < 0.35:
            light_lux = random.uniform(2000, 5200)
    else:
        # Severe disease -> clearly stressed environment.
        temperature_c = random.choice([random.uniform(5, 14.5), random.uniform(36.0, 42)])
        humidity_percent = random.choice([random.uniform(15, 29.0), random.uniform(81.0, 95.0)])
        soil_moisture = random.choice([random.uniform(0.05, 0.19), random.uniform(0.81, 0.95)])
        light_lux = random.uniform(500, 4500)

    return {
        "temperature_c": float(temperature_c),
        "humidity_percent": float(humidity_percent),
        "soil_moisture": float(soil_moisture),
        "light_lux": float(light_lux),
    }


def infer_sensor_health(payload: Dict[str, float]) -> Tuple[str, float, str]:
    """
    Rule-based stress/health inference matching the initial backend logic.
    """
    score = 100.0

    # Very simple heuristic scoring – replace later with a proper ML model.
    if payload["temperature_c"] < 15 or payload["temperature_c"] > 35:
        score -= 20
    if payload["humidity_percent"] < 30 or payload["humidity_percent"] > 80:
        score -= 20
    if payload["soil_moisture"] < 0.2 or payload["soil_moisture"] > 0.8:
        score -= 20
    if payload["light_lux"] < 5000:
        score -= 10

    score = max(0.0, min(100.0, score))

    if score >= 70:
        stress = "Low"
        recommendation = "Conditions look healthy. Continue monitoring."
    elif score >= 40:
        stress = "Moderate"
        recommendation = "Check irrigation, nutrients, and pests."
    else:
        stress = "Severe"
        recommendation = "High stress detected. Inspect plants urgently."

    return stress, float(score), recommendation


def build_sensor_snapshot_doc(payload: Dict[str, float]) -> Dict[str, Any]:
    stress, score, recommendation = infer_sensor_health(payload)
    return {
        "created_at": datetime.now(timezone.utc),
        **payload,
        "health_score": score,
        "stress_level": stress,
        "recommendation": recommendation,
    }

