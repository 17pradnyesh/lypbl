from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import JSONResponse
from bson.objectid import ObjectId
from ..database import get_db
from motor.motor_asyncio import AsyncIOMotorDatabase
import base64
import csv
import io
from datetime import datetime, timezone


router = APIRouter()


@router.get("/next")
async def get_next_unlabeled(db: AsyncIOMotorDatabase = Depends(get_db)) -> JSONResponse:
    """Return the most recent prediction_log document without a `true_label` field.

    The response contains the document _id (as string), the base64 image payload
    (if available), the predicted disease, confidence and other metadata to help
    a human labeler decide the correct label.
    """
    doc = await db["prediction_logs"].find_one({"true_label": {"$exists": False}}, sort=[("created_at", -1)])
    if not doc:
        return JSONResponse(content={"message": "No unlabeled items found"}, status_code=204)

    image_b64 = None
    content_type = None
    if "image" in doc and doc["image"] is not None:
        try:
            image_bytes = bytes(doc["image"])
            image_b64 = base64.b64encode(image_bytes).decode("ascii")
            content_type = doc.get("content_type", "image/jpeg")
        except Exception:
            image_b64 = None

    payload: Dict[str, Any] = {
        "id": str(doc["_id"]),
        "created_at": doc.get("created_at"),
        "filename": doc.get("filename"),
        "content_type": content_type,
        "image_base64": image_b64,
        "disease_prediction": doc.get("disease_prediction", doc.get("disease", {})),
        "offline": doc.get("offline", False),
    }
    return JSONResponse(content=payload)


@router.post("/{doc_id}")
async def submit_label(doc_id: str, payload: Dict[str, Any], db: AsyncIOMotorDatabase = Depends(get_db)) -> JSONResponse:
    """Attach a `true_label` to the prediction_logs document.

    Payload should be JSON like: {"true_label": "Tomato_Late_blight", "notes": "..."}
    """
    try:
        oid = ObjectId(doc_id)
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid document id")

    true_label = payload.get("true_label")
    if not true_label:
        raise HTTPException(status_code=400, detail="true_label is required in payload")

    update = {
        "$set": {
            "true_label": true_label,
            "label_notes": payload.get("notes", ""),
            "labeled_at": datetime.now(timezone.utc),
        }
    }
    res = await db["prediction_logs"].update_one({"_id": oid}, update)
    if res.matched_count == 0:
        raise HTTPException(status_code=404, detail="Document not found")

    return JSONResponse(content={"ok": True, "doc_id": doc_id})


@router.get("/export")
async def export_labels(db: AsyncIOMotorDatabase = Depends(get_db)) -> Response:
    """Export all labeled prediction_logs as a CSV file for offline analysis.
    Columns: _id,created_at,filename,true_label,predicted_label,confidence,severity,offline
    """
    cursor = db["prediction_logs"].find({"true_label": {"$exists": True}})

    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["_id", "created_at", "filename", "true_label", "predicted_label", "confidence", "severity", "offline"])

    async for doc in cursor:
        pid = str(doc.get("_id"))
        created = doc.get("created_at")
        filename = doc.get("filename")
        true_label = doc.get("true_label")
        pred = doc.get("disease_prediction") or doc.get("disease") or {}
        pred_label = pred.get("disease") if isinstance(pred, dict) else None
        confidence = pred.get("confidence") if isinstance(pred, dict) else None
        severity = pred.get("severity") if isinstance(pred, dict) else None
        offline = doc.get("offline", False)
        writer.writerow([pid, created, filename, true_label, pred_label, confidence, severity, offline])

    csv_bytes = output.getvalue().encode("utf-8")
    return Response(content=csv_bytes, media_type="text/csv", headers={"Content-Disposition": "attachment; filename=labels.csv"})
