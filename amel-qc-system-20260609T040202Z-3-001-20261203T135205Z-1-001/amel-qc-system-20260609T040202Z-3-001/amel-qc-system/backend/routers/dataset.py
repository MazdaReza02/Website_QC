import os
import uuid
import shutil
import aiofiles
from datetime import datetime
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import Optional, List

from core.database import get_db, DatasetItem
from models.schemas import DatasetItemSchema, BulkDeleteRequest, ActionMessage
from core.config import settings

router = APIRouter(prefix="/api/dataset", tags=["Dataset"])


@router.get("/", response_model=List[DatasetItemSchema])
def get_dataset(
    label: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Ambil semua item dataset. Filter by label: 'normal' atau 'defect'."""
    query = db.query(DatasetItem)
    if label and label in ["normal", "defect"]:
        query = query.filter(DatasetItem.label == label)
    return query.order_by(DatasetItem.added_at.desc()).all()


@router.post("/upload", response_model=DatasetItemSchema)
async def upload_dataset_image(
    file: UploadFile = File(...),
    label: str = Form(...),
    notes: Optional[str] = Form(default=None),
    db: Session = Depends(get_db)
):
    """Upload gambar baru ke dataset latih KNN. Label: 'normal' atau 'defect'."""
    if label not in ["normal", "defect"]:
        raise HTTPException(status_code=400, detail="Label harus 'normal' atau 'defect'.")

    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/bmp", "image/jpg"]
    if file.content_type not in allowed_types:
        raise HTTPException(status_code=400, detail=f"Format file tidak didukung: {file.content_type}")

    # Generate unique filename
    file_ext = os.path.splitext(file.filename or "image.jpg")[1].lower() or ".jpg"
    unique_filename = f"{uuid.uuid4()}{file_ext}"
    save_path = os.path.join(settings.dataset_path, label, unique_filename)

    # Save file
    image_bytes = await file.read()
    async with aiofiles.open(save_path, "wb") as f:
        await f.write(image_bytes)

    # Record in database
    item = DatasetItem(
        filename=unique_filename,
        label=label,
        filepath=save_path,
        notes=notes,
        added_at=datetime.utcnow()
    )
    db.add(item)
    db.commit()
    db.refresh(item)

    return DatasetItemSchema(
        id=item.id,
        filename=item.filename,
        label=item.label,
        filepath=item.filepath,
        added_at=item.added_at,
        notes=item.notes
    )


@router.delete("/{item_id}")
def delete_dataset_item(item_id: int, db: Session = Depends(get_db)):
    """Hapus gambar dari dataset latih."""
    item = db.query(DatasetItem).filter(DatasetItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=404, detail="Item tidak ditemukan.")

    # Delete physical file
    if os.path.exists(item.filepath):
        os.remove(item.filepath)

    db.delete(item)
    db.commit()
    return {"message": f"Item ID {item_id} berhasil dihapus.", "id": item_id}


@router.post("/bulk-delete", response_model=ActionMessage)
def bulk_delete_dataset(request: BulkDeleteRequest, db: Session = Depends(get_db)):
    """Hapus beberapa gambar dari dataset sekaligus."""
    if not request.ids:
        raise HTTPException(status_code=400, detail="Daftar ID tidak boleh kosong.")

    items = db.query(DatasetItem).filter(DatasetItem.id.in_(request.ids)).all()
    count = len(items)
    if count == 0:
        raise HTTPException(status_code=404, detail="Tidak ada item dataset yang ditemukan.")

    for item in items:
        if os.path.exists(item.filepath):
            try:
                os.remove(item.filepath)
            except Exception:
                pass
        db.delete(item)

    db.commit()
    return ActionMessage(message=f"{count} gambar dataset berhasil dihapus.", count=count)


@router.get("/count")
def get_dataset_count(db: Session = Depends(get_db)):
    """Hitung jumlah item dataset per label."""
    total = db.query(DatasetItem).count()
    normal = db.query(DatasetItem).filter(DatasetItem.label == "normal").count()
    defect = db.query(DatasetItem).filter(DatasetItem.label == "defect").count()
    return {"total": total, "normal": normal, "defect": defect}
