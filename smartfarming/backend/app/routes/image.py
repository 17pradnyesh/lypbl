from typing import Any, Dict, Optional, Tuple

from datetime import datetime, timezone
from bson.binary import Binary

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image
import io
import base64
import os

import requests

from ..utils import predict_h5, predict_tflite
from ..database import get_db
from motor.motor_asyncio import AsyncIOMotorDatabase
from ..utils.sensor_infer import (
    build_sensor_snapshot_doc,
    generate_fake_sensor_payload,
    generate_sensor_payload_matching_disease,
)


router = APIRouter()


def _compute_overall_health(disease_health: float, sensor_health: Optional[float]) -> Tuple[float, str]:
    """
    Combine disease-based health score with sensor-based health score.

    - PRD health score range is 0..100.
    - If sensor health is missing, overall is disease health.
    """
    if sensor_health is None:
        overall = float(disease_health)
    else:
        # Simple weighted average: sensor is slightly more relevant for stress.
        overall = 0.4 * float(disease_health) + 0.6 * float(sensor_health)

    overall = max(0.0, min(100.0, overall))

    if overall >= 80:
        status = "Healthy"
    elif overall >= 50:
        status = "At Risk"
    else:
        status = "Critical"

    return overall, status


async def _get_sensor_snapshot_for_combine(
    db: AsyncIOMotorDatabase,
    demo_sensor: bool,
    disease_health_score: Optional[float] = None,
    disease_severity: Optional[str] = None,
) -> Optional[Dict[str, Any]]:
    """
    Get sensor snapshot doc to combine with disease prediction.

    If `demo_sensor` is true, insert a correlated demo sensor reading each time
    (correlated with disease prediction so it looks consistent).
    """
    if demo_sensor:
        if disease_health_score is not None:
            payload = generate_sensor_payload_matching_disease(
                disease_health_score=disease_health_score,
                disease_severity=disease_severity or "",
            )
        else:
            payload = generate_fake_sensor_payload()
        doc = build_sensor_snapshot_doc(payload)
        await db["sensor_logs"].insert_one(doc)
        return doc

    doc = await db["sensor_logs"].find_one(sort=[("created_at", -1)])
    return doc


@router.post("/predict")
async def predict_image(
    file: UploadFile = File(..., description="Leaf image file"),
    offline: bool = False,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> JSONResponse:
    """
    Run disease prediction on an uploaded leaf image.

    - `offline=False` → use the cloud/online model (.h5)
    - `offline=True`  → use the TensorFlow Lite model (for Raspberry Pi / edge)

    For now this function is a thin wrapper around utility modules. The
    utilities can later be wired to your trained models.
    """
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=400, detail="Invalid image file") from exc

    if offline:
        result = predict_tflite.predict_image(image)
    else:
        result = predict_h5.predict_image(image)

    # Ensure the response shape matches the PRD expectations.
    payload: Dict[str, Any] = {
        "plant": result.get("plant", "unknown"),
        "disease": result.get("disease", "unknown"),
        "confidence": float(result.get("confidence", 0.0)),
        "severity": result.get("severity", "Unknown"),
        "health_score": float(result.get("health_score", 0.0)),
        "extra_metrics": result.get("extra_metrics", {}),
    }

    # Log to MongoDB
    await db["prediction_logs"].insert_one(
        {
            "created_at": datetime.now(timezone.utc),
            "offline": bool(offline),
            "filename": getattr(file, "filename", None),
            "content_type": getattr(file, "content_type", None),
            "image": Binary(contents),
            **payload,
        }
    )

    return JSONResponse(content=payload)


@router.post("/plant-health")
async def predict_plant_health(
    file: UploadFile = File(..., description="Leaf image file"),
    offline: bool = False,
    demo_sensor: bool = False,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> JSONResponse:
    """
    Run disease prediction and combine it with latest (or demo) sensor health.

    This is the main endpoint used by the UI for "overall plant health".
    """
    try:
        contents = await file.read()
        image = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception as exc:  # pragma: no cover - defensive
        raise HTTPException(status_code=400, detail="Invalid image file") from exc

    if offline:
        disease = predict_tflite.predict_image(image)
    else:
        disease = predict_h5.predict_image(image)

    sensor_doc = await _get_sensor_snapshot_for_combine(
        db=db,
        demo_sensor=demo_sensor,
        disease_health_score=float(disease.get("health_score", 0.0)),
        disease_severity=disease.get("severity", ""),
    )
    sensor_health = float(sensor_doc["health_score"]) if sensor_doc and "health_score" in sensor_doc else None
    sensor_created_at = sensor_doc.get("created_at") if sensor_doc else None
    sensor_created_at_iso = (
        sensor_created_at.isoformat() if hasattr(sensor_created_at, "isoformat") else sensor_created_at
    )
    overall_health_score, overall_status = _compute_overall_health(
        disease_health=float(disease.get("health_score", 0.0)),
        sensor_health=sensor_health,
    )

    # Base64 image is returned so the UI can display captured images too.
    image_content_type = file.content_type or "image/jpeg"
    image_b64 = base64.b64encode(contents).decode("ascii")

    payload = {
        "disease_prediction": {
            "plant": disease.get("plant"),
            "disease": disease.get("disease"),
            "confidence": float(disease.get("confidence", 0.0)),
            "severity": disease.get("severity"),
            "disease_health_score": float(disease.get("health_score", 0.0)),
            "extra_metrics": disease.get("extra_metrics", {}),
        },
        "sensor_snapshot": (
            {
                "created_at": sensor_created_at_iso,
                "temperature_c": sensor_doc.get("temperature_c"),
                "humidity_percent": sensor_doc.get("humidity_percent"),
                "soil_moisture": sensor_doc.get("soil_moisture"),
                "light_lux": sensor_doc.get("light_lux"),
                "stress_level": sensor_doc.get("stress_level"),
                "sensor_health_score": float(sensor_doc.get("health_score", 0.0)),
                "recommendation": sensor_doc.get("recommendation", ""),
            }
            if sensor_doc
            else None
        ),
        "overall": {
            "overall_health_score": float(overall_health_score),
            "overall_status": overall_status,
        },
        "image": {
            "base64": image_b64,
            "content_type": image_content_type,
        },
    }
    # Persist the full result + image to MongoDB for auditing and later analysis.
    await db["prediction_logs"].insert_one(
        {
            "created_at": datetime.now(timezone.utc),
            "offline": bool(offline),
            "filename": getattr(file, "filename", None),
            "content_type": image_content_type,
            "image": Binary(contents),
            "disease_prediction": payload["disease_prediction"],
            "sensor_snapshot": payload["sensor_snapshot"],
            "overall": payload["overall"],
        }
    )

    return JSONResponse(content=payload)


@router.get("/pi/plant-health")
async def predict_pi_plant_health(
    offline: bool = False,
    demo_sensor: bool = False,
    include_image: bool = True,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> JSONResponse:
    """
    Fetch a snapshot image from Raspberry Pi camera and run plant-health prediction.

    Configure this in the backend environment:
    - `PI_CAMERA_SNAPSHOT_URL` (example: http://raspberrypi:8080/snapshot.jpg)
    """
    pi_url = os.getenv("PI_CAMERA_SNAPSHOT_URL", "")
    if not pi_url:
        raise HTTPException(
            status_code=500,
            detail="PI_CAMERA_SNAPSHOT_URL is not set. Set it to the Pi camera snapshot URL.",
        )

    try:
        resp = requests.get(pi_url, timeout=25)
        resp.raise_for_status()
        contents = resp.content
        image_content_type = resp.headers.get("content-type", "image/jpeg")
        image = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to fetch Pi camera image: {exc}") from exc

    if offline:
        disease = predict_tflite.predict_image(image)
    else:
        disease = predict_h5.predict_image(image)

    sensor_doc = await _get_sensor_snapshot_for_combine(
        db=db,
        demo_sensor=demo_sensor,
        disease_health_score=float(disease.get("health_score", 0.0)),
        disease_severity=disease.get("severity", ""),
    )
    sensor_health = float(sensor_doc["health_score"]) if sensor_doc and "health_score" in sensor_doc else None
    sensor_created_at = sensor_doc.get("created_at") if sensor_doc else None
    sensor_created_at_iso = (
        sensor_created_at.isoformat() if hasattr(sensor_created_at, "isoformat") else sensor_created_at
    )
    overall_health_score, overall_status = _compute_overall_health(
        disease_health=float(disease.get("health_score", 0.0)),
        sensor_health=sensor_health,
    )

    payload = {
        "disease_prediction": {
            "plant": disease.get("plant"),
            "disease": disease.get("disease"),
            "confidence": float(disease.get("confidence", 0.0)),
            "severity": disease.get("severity"),
            "disease_health_score": float(disease.get("health_score", 0.0)),
            "extra_metrics": disease.get("extra_metrics", {}),
        },
        "sensor_snapshot": (
            {
                "created_at": sensor_created_at_iso,
                "temperature_c": sensor_doc.get("temperature_c"),
                "humidity_percent": sensor_doc.get("humidity_percent"),
                "soil_moisture": sensor_doc.get("soil_moisture"),
                "light_lux": sensor_doc.get("light_lux"),
                "stress_level": sensor_doc.get("stress_level"),
                "sensor_health_score": float(sensor_doc.get("health_score", 0.0)),
                "recommendation": sensor_doc.get("recommendation", ""),
            }
            if sensor_doc
            else None
        ),
        "overall": {
            "overall_health_score": float(overall_health_score),
            "overall_status": overall_status,
        },
        "image": None,
    }

    if include_image:
        payload["image"] = {
            "base64": base64.b64encode(contents).decode("ascii"),
            "content_type": image_content_type,
        }

    # Store Pi-captured image and prediction details in MongoDB as well.
    try:
        await db["prediction_logs"].insert_one(
            {
                "created_at": datetime.now(timezone.utc),
                "offline": bool(offline),
                "source": "pi_snapshot",
                "content_type": image_content_type,
                "image": Binary(contents),
                "disease_prediction": payload["disease_prediction"],
                "sensor_snapshot": payload["sensor_snapshot"],
                "overall": payload["overall"],
            }
        )
    except Exception:
        # Don't fail the API if DB write fails; log table is helpful but optional.
        pass

    return JSONResponse(content=payload)

