import os
import uuid
import json
import shutil
import aiofiles
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from typing import Optional

from core.database import get_db, InspectionLog
from models.schemas import InspectionResult
from services.knn_classifier import knn_classifier
from core.config import settings

router = APIRouter(prefix="/api/inspect", tags=["Inspeksi"])


@router.post("/", response_model=InspectionResult)
async def inspect_product(
    file: UploadFile = File(...),
    operator_name: str = Form(default="Operator"),
    db: Session = Depends(get_db)
):
    """
    Upload gambar produk → sistem akan menganalisis menggunakan KNN
    dan mengembalikan hasil prediksi (Normal / Defect) beserta confidence score.
    """
    # Validate file type
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/bmp", "image/jpg"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Format file tidak didukung: {file.content_type}. Gunakan JPG, PNG, atau WebP."
        )

    # Read image bytes
    image_bytes = await file.read()

    # Run KNN prediction
    result = knn_classifier.predict(image_bytes)

    # Save image to inspections folder
    file_ext = os.path.splitext(file.filename or "image.jpg")[1].lower() or ".jpg"
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    save_path = os.path.join(settings.inspections_path, unique_filename)

    async with aiofiles.open(save_path, "wb") as f:
        await f.write(image_bytes)

    # Log to database
    log_entry = InspectionLog(
        image_filename=unique_filename,
        prediction=result["prediction"],
        confidence=result["confidence"],
        features=json.dumps(result.get("features", {})),
        operator_name=operator_name,
        created_at=datetime.utcnow()
    )
    db.add(log_entry)
    db.commit()
    db.refresh(log_entry)

    return InspectionResult(
        id=log_entry.id,
        image_filename=unique_filename,
        prediction=result["prediction"],
        confidence=result["confidence"],
        features=result.get("features"),
        created_at=log_entry.created_at,
        operator_name=operator_name
    )
