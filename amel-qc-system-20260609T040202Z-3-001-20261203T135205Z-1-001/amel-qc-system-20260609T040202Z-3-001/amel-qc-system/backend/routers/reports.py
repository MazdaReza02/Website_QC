import os
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
import csv
import io
from fastapi.responses import StreamingResponse

from core.database import get_db, InspectionLog
from core.config import settings
from models.schemas import (
    InspectionResult,
    StatsSchema,
    DailyStatSchema,
    BulkDeleteRequest,
    ActionMessage,
)

router = APIRouter(prefix="/api/reports", tags=["Laporan"])


@router.get("/", response_model=List[InspectionResult])
def get_reports(
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    prediction_filter: Optional[str] = Query(default=None, alias="filter"),
    db: Session = Depends(get_db)
):
    """Ambil riwayat inspeksi. Filter: 'Normal', 'Defect'."""
    query = db.query(InspectionLog)
    if prediction_filter in ["Normal", "Defect"]:
        query = query.filter(InspectionLog.prediction == prediction_filter)
    logs = query.order_by(InspectionLog.created_at.desc()).offset(offset).limit(limit).all()
    return [
        InspectionResult(
            id=log.id,
            image_filename=log.image_filename,
            prediction=log.prediction,
            confidence=log.confidence,
            created_at=log.created_at,
            operator_name=log.operator_name
        )
        for log in logs
    ]


@router.get("/stats", response_model=StatsSchema)
def get_stats(db: Session = Depends(get_db)):
    """Hitung statistik ringkasan inspeksi."""
    from core.database import DatasetItem

    total = db.query(InspectionLog).count()
    normal = db.query(InspectionLog).filter(InspectionLog.prediction == "Normal").count()
    defect = db.query(InspectionLog).filter(InspectionLog.prediction == "Defect").count()
    defect_rate = (defect / total * 100) if total > 0 else 0.0

    total_ds = db.query(DatasetItem).count()
    ds_normal = db.query(DatasetItem).filter(DatasetItem.label == "normal").count()
    ds_defect = db.query(DatasetItem).filter(DatasetItem.label == "defect").count()

    return StatsSchema(
        total_inspections=total,
        total_normal=normal,
        total_defect=defect,
        defect_rate=round(defect_rate, 2),
        total_dataset=total_ds,
        dataset_normal=ds_normal,
        dataset_defect=ds_defect,
    )


@router.get("/daily", response_model=List[DailyStatSchema])
def get_daily_stats(days: int = Query(default=7, le=30), db: Session = Depends(get_db)):
    """Statistik harian selama N hari terakhir."""
    result = []
    today = datetime.utcnow().date()
    for i in range(days - 1, -1, -1):
        day = today - timedelta(days=i)
        day_start = datetime.combine(day, datetime.min.time())
        day_end = datetime.combine(day, datetime.max.time())
        logs = db.query(InspectionLog).filter(
            InspectionLog.created_at >= day_start,
            InspectionLog.created_at <= day_end
        ).all()
        total = len(logs)
        normal = sum(1 for l in logs if l.prediction == "Normal")
        defect = sum(1 for l in logs if l.prediction == "Defect")
        result.append(DailyStatSchema(
            date=day.strftime("%d/%m"),
            total=total,
            normal=normal,
            defect=defect
        ))
    return result


@router.get("/export-csv")
def export_csv(db: Session = Depends(get_db)):
    """Export semua riwayat inspeksi ke CSV."""
    logs = db.query(InspectionLog).order_by(InspectionLog.created_at.desc()).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Waktu", "Operator", "File Gambar", "Hasil", "Confidence (%)"])
    for log in logs:
        writer.writerow([
            log.id,
            log.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            log.operator_name,
            log.image_filename,
            log.prediction,
            f"{log.confidence:.2f}"
        ])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=laporan_inspeksi.csv"}
    )


# ── Fitur Hapus Riwayat Laporan (Delete Features) ────────────────────

@router.delete("/{log_id}", response_model=ActionMessage)
def delete_report(log_id: int, db: Session = Depends(get_db)):
    """Hapus satu riwayat inspeksi berdasarkan ID."""
    log = db.query(InspectionLog).filter(InspectionLog.id == log_id).first()
    if not log:
        raise HTTPException(status_code=404, detail="Riwayat inspeksi tidak ditemukan.")

    # Hapus file gambar jika ada
    if log.image_filename:
        img_path = os.path.join(settings.inspections_path, log.image_filename)
        if os.path.exists(img_path):
            try:
                os.remove(img_path)
            except Exception:
                pass

    db.delete(log)
    db.commit()
    return ActionMessage(message=f"Log inspeksi #{log_id} berhasil dihapus.")


@router.post("/bulk-delete", response_model=ActionMessage)
def bulk_delete_reports(request: BulkDeleteRequest, db: Session = Depends(get_db)):
    """Hapus beberapa riwayat inspeksi sekaligus."""
    if not request.ids:
        raise HTTPException(status_code=400, detail="Daftar ID tidak boleh kosong.")

    logs = db.query(InspectionLog).filter(InspectionLog.id.in_(request.ids)).all()
    count = len(logs)
    if count == 0:
        raise HTTPException(status_code=404, detail="Tidak ada log inspeksi yang ditemukan untuk dihapus.")

    for log in logs:
        if log.image_filename:
            img_path = os.path.join(settings.inspections_path, log.image_filename)
            if os.path.exists(img_path):
                try:
                    os.remove(img_path)
                except Exception:
                    pass
        db.delete(log)

    db.commit()
    return ActionMessage(message=f"{count} riwayat inspeksi berhasil dihapus.", count=count)


@router.delete("/clear/all", response_model=ActionMessage)
def clear_all_reports(db: Session = Depends(get_db)):
    """Kosongkan seluruh riwayat inspeksi."""
    logs = db.query(InspectionLog).all()
    count = len(logs)
    for log in logs:
        if log.image_filename:
            img_path = os.path.join(settings.inspections_path, log.image_filename)
            if os.path.exists(img_path):
                try:
                    os.remove(img_path)
                except Exception:
                    pass
        db.delete(log)

    db.commit()
    return ActionMessage(message="Semua riwayat inspeksi berhasil dibersihkan.", count=count)
