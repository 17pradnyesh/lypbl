from typing import Any, Dict

from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field

from motor.motor_asyncio import AsyncIOMotorDatabase

from ..database import get_db

from ..utils.sensor_infer import (
    build_sensor_snapshot_doc,
    generate_fake_sensor_payload,
    infer_sensor_health,
)


router = APIRouter()


class SensorPayload(BaseModel):
    temperature_c: float = Field(..., description="Ambient temperature in Celsius")
    humidity_percent: float = Field(..., description="Relative humidity in %")
    soil_moisture: float = Field(..., description="Soil moisture (0–1 or sensor units)")
    light_lux: float = Field(..., description="Light intensity in lux")


class SensorInferenceResult(BaseModel):
    stress_level: str
    health_score: float
    recommendation: str


class SensorSnapshot(BaseModel):
    """Full snapshot returned to the frontend, combining raw sensor values + inference."""

    created_at: datetime
    temperature_c: float
    humidity_percent: float
    soil_moisture: float
    light_lux: float
    stress_level: str
    health_score: float
    recommendation: str


@router.post("/ingest", response_model=SensorInferenceResult)
async def ingest_sensor_data(
    payload: SensorPayload,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> SensorInferenceResult:
    """
    Ingest sensor readings from IoT devices and return a simple stress/health estimate.

    Frontend clients should NOT post here directly; they should use the
    `/sensor/latest` endpoint to read the most recent snapshot.
    """
    values = payload.model_dump()
    stress, score, recommendation = infer_sensor_health(values)

    result = SensorInferenceResult(
        stress_level=stress,
        health_score=score,
        recommendation=recommendation,
    )

    # Log to MongoDB
    await db["sensor_logs"].insert_one(
        {
            "created_at": datetime.now(timezone.utc),
            "temperature_c": values["temperature_c"],
            "humidity_percent": values["humidity_percent"],
            "soil_moisture": values["soil_moisture"],
            "light_lux": values["light_lux"],
            "health_score": score,
            "stress_level": stress,
            "recommendation": recommendation,
        }
    )

    return result


@router.get("/latest", response_model=SensorSnapshot | None)
async def get_latest_sensor_snapshot(
    demo: bool = False,
    db: AsyncIOMotorDatabase = Depends(get_db),
) -> SensorSnapshot | None:
    """
    Return the latest sensor snapshot (raw readings + derived stress metrics).

    This is meant for dashboards / frontends that want to display the
    most recent IoT sensor state.
    """
    if demo:
        payload = generate_fake_sensor_payload()
        doc = build_sensor_snapshot_doc(payload)
        await db["sensor_logs"].insert_one(doc)
        return SensorSnapshot(**doc)

    doc = await db["sensor_logs"].find_one(sort=[("created_at", -1)])
    if not doc:
        return None

    return SensorSnapshot(
        created_at=doc["created_at"],
        temperature_c=doc["temperature_c"],
        humidity_percent=doc["humidity_percent"],
        soil_moisture=doc["soil_moisture"],
        light_lux=doc["light_lux"],
        stress_level=doc["stress_level"],
        health_score=doc["health_score"],
        recommendation=doc.get("recommendation", ""),
    )

