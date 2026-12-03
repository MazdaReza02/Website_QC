from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


# ── Inspection Schemas ──────────────────────────────────────────────
class InspectionResult(BaseModel):
    id: Optional[int] = None
    image_filename: str
    prediction: str          # "Normal" or "Defect"
    confidence: float
    features: Optional[dict] = None
    created_at: Optional[datetime] = None
    operator_name: Optional[str] = "Operator"

    class Config:
        from_attributes = True


# ── Dataset Schemas ─────────────────────────────────────────────────
class DatasetItemSchema(BaseModel):
    id: Optional[int] = None
    filename: str
    label: str               # "normal" or "defect"
    filepath: str
    added_at: Optional[datetime] = None
    notes: Optional[str] = None

    class Config:
        from_attributes = True


# ── Report / Stats Schemas ──────────────────────────────────────────
class StatsSchema(BaseModel):
    total_inspections: int
    total_normal: int
    total_defect: int
    defect_rate: float
    total_dataset: int
    dataset_normal: int
    dataset_defect: int


class DailyStatSchema(BaseModel):
    date: str
    total: int
    normal: int
    defect: int


# ── Delete / Bulk Action Schemas ────────────────────────────────────
class BulkDeleteRequest(BaseModel):
    ids: List[int]


class ActionMessage(BaseModel):
    message: str
    count: Optional[int] = None


# ── Auth & User Schemas ─────────────────────────────────────────────
class UserResponse(BaseModel):
    id: int
    username: str
    full_name: str
    role: str
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class UserCreate(BaseModel):
    username: str
    password: str
    full_name: str
    role: str = "operator"   # "admin" or "operator"


class LoginRequest(BaseModel):
    username: str
    password: str


class LoginResponse(BaseModel):
    token: str
    user: UserResponse
